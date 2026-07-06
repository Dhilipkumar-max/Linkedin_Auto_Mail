import logging
import time

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.models.entities import (
    Company,
    Internship,
    InternshipStatus,
    LogLevel,
    ProcessingStatus,
    RawPost,
    Recruiter,
    SystemLog,
)
from app.services.parser.engine import DeterministicParser
from app.services.parser.metrics import metrics_store
from app.services.settings import config_cache

logger = logging.getLogger(__name__)


class ParserPipelineService:
    def __init__(self):
        self.engine = DeterministicParser()

    async def process_batch(self):
        metrics_store.status = "Running"
        batch_size = int(config_cache.get("parser.batch_size", 50))

        start_time = time.time()
        processed_count = 0
        success_count = 0
        failed_count = 0
        dup_count = 0
        error_msg = None

        async with AsyncSessionLocal() as db:
            try:
                # 1. Fetch PENDING records
                query = (
                    select(RawPost)
                    .where(RawPost.processing_status == ProcessingStatus.PENDING)
                    .limit(batch_size)
                )
                result = await db.execute(query)
                posts = result.scalars().all()

                if not posts:
                    metrics_store.status = "Idle"
                    return 0

                # Mark as PROCESSING immediately
                for p in posts:
                    p.processing_status = ProcessingStatus.PROCESSING
                await db.commit()

                processed_count = len(posts)

                for post in posts:
                    try:
                        # 2. Extract Fields
                        parsed_data = self.engine.parse(
                            post.raw_text, company_fallback=post.company_name
                        )

                        # 3. Validation
                        company_name = parsed_data.get("company")
                        apply_link = parsed_data.get("apply_link")

                        if not company_name or not apply_link:
                            raise ValueError(
                                f"Mandatory fields missing. Company: {bool(company_name)}, Link: {bool(apply_link)}"
                            )

                        # 4. Duplicate Detection
                        # Check Internship by apply_link
                        dup_query = select(Internship).where(
                            Internship.apply_link == apply_link
                        )
                        dup_result = await db.execute(dup_query)
                        if dup_result.scalars().first():
                            dup_count += 1
                            post.processing_status = (
                                ProcessingStatus.PROCESSED
                            )  # Mark processed but skipped
                            # Log duplicate
                            await self._log_error(
                                db,
                                f"Duplicate detected for RawPost {post.id}: URL {apply_link} exists.",
                                LogLevel.INFO,
                            )
                            continue

                        # 5. Entity Get-or-Create
                        # Company
                        comp_query = select(Company).where(Company.name == company_name)
                        comp_res = await db.execute(comp_query)
                        company = comp_res.scalars().first()
                        if not company:
                            company = Company(name=company_name)
                            db.add(company)
                            await db.flush()

                        # Recruiter (if author provided)
                        recruiter = None
                        if post.post_author_name and post.author_profile_url:
                            rec_query = select(Recruiter).where(
                                Recruiter.linkedin_profile_url
                                == post.author_profile_url
                            )
                            rec_res = await db.execute(rec_query)
                            recruiter = rec_res.scalars().first()
                            if not recruiter:
                                recruiter = Recruiter(
                                    company_id=company.id,
                                    name=self.engine.normalize_text(
                                        post.post_author_name
                                    ),
                                    linkedin_profile_url=post.author_profile_url,
                                )
                                db.add(recruiter)
                                await db.flush()

                        # Internship
                        internship = Internship(
                            raw_post_id=post.id,
                            company_id=company.id,
                            recruiter_id=recruiter.id if recruiter else None,
                            title=parsed_data.get("title"),
                            location=parsed_data.get("location"),
                            apply_link=apply_link,
                            status=InternshipStatus.NEW,
                        )
                        db.add(internship)

                        # Success
                        post.processing_status = ProcessingStatus.PROCESSED
                        success_count += 1

                    except ValueError as ve:
                        # Validation Error
                        failed_count += 1
                        post.processing_status = ProcessingStatus.FAILED
                        await self._log_error(
                            db,
                            f"Validation Error on RawPost {post.id}: {str(ve)}",
                            LogLevel.WARN,
                        )
                    except Exception as e:
                        # Parser Error
                        failed_count += 1
                        post.processing_status = ProcessingStatus.FAILED
                        await self._log_error(
                            db,
                            f"Parser Error on RawPost {post.id}: {str(e)}",
                            LogLevel.ERROR,
                        )

                await db.commit()

            except Exception as e:
                logger.error(f"Batch processing failed: {e}")
                error_msg = str(e)
            finally:
                metrics_store.status = "Idle"
                duration = time.time() - start_time
                metrics_store.record_run(
                    processed_count,
                    success_count,
                    failed_count,
                    dup_count,
                    duration,
                    error_msg,
                )

        return processed_count

    async def get_queue_size(self) -> int:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(func.count())
                .select_from(RawPost)
                .where(RawPost.processing_status == ProcessingStatus.PENDING)
            )
            return result.scalar() or 0

    async def _log_error(self, db: AsyncSession, message: str, level: LogLevel):
        log = SystemLog(log_level=level, module_name="ParserPipeline", message=message)
        db.add(log)
