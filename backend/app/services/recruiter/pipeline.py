import logging
import time

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import AsyncSessionLocal
from app.models.entities import (
    Internship,
    LogLevel,
    ProcessingStatus,
    Recruiter,
    SystemLog,
)
from app.services.recruiter.engine import DeterministicRecruiterExtractor
from app.services.recruiter.metrics import recruiter_metrics
from app.services.settings import config_cache

logger = logging.getLogger(__name__)


class RecruiterPipelineService:
    def __init__(self):
        self.engine = DeterministicRecruiterExtractor()

    async def process_batch(self):
        recruiter_metrics.status = "Running"
        batch_size = int(config_cache.get("recruiter.batch_size", 50))

        start_time = time.time()
        processed_count = 0
        created_count = 0
        updated_count = 0
        merged_count = 0
        failed_count = 0

        async with AsyncSessionLocal() as db:
            try:
                # 1. Fetch PENDING records
                query = (
                    select(Internship)
                    .options(selectinload(Internship.raw_post))
                    .where(Internship.recruiter_status == ProcessingStatus.PENDING)
                    .limit(batch_size)
                )
                result = await db.execute(query)
                internships = result.scalars().all()

                if not internships:
                    recruiter_metrics.status = "Idle"
                    return 0

                # Mark as PROCESSING immediately
                for intern in internships:
                    intern.recruiter_status = ProcessingStatus.PROCESSING
                await db.commit()

                processed_count = len(internships)

                for intern in internships:
                    try:
                        raw_post = intern.raw_post
                        if not raw_post:
                            raise ValueError("Orphaned Internship: Missing RawPost.")

                        # 2. Extract Data
                        extracted = self.engine.extract(
                            name=raw_post.post_author_name,
                            profile_url=raw_post.author_profile_url,
                            raw_html=raw_post.raw_html,
                            headline_fallback="",  # Headline not stored in raw post directly, but could be in raw_text
                        )

                        # 3. Validation
                        name = extracted.get("name")
                        linkedin_url = extracted.get("linkedin_profile_url")

                        if not name or not linkedin_url:
                            raise ValueError(
                                f"Mandatory fields missing. Name: {bool(name)}, URL: {bool(linkedin_url)}"
                            )

                        pub_id = extracted.get("public_identifier")
                        member_id = extracted.get("member_id")
                        job_title = extracted.get("job_title")

                        # 4. Duplicate Detection
                        # We search by profile_url, member_id, or public_identifier
                        filters = [Recruiter.linkedin_profile_url == linkedin_url]
                        if pub_id:
                            filters.append(Recruiter.public_identifier == pub_id)
                        if member_id:
                            filters.append(Recruiter.member_id == member_id)

                        rec_query = select(Recruiter).where(or_(*filters))
                        rec_res = await db.execute(rec_query)
                        existing_recruiter = rec_res.scalars().first()

                        if existing_recruiter:
                            # Merge duplicates (Update missing fields)
                            merged_count += 1
                            if not existing_recruiter.member_id and member_id:
                                existing_recruiter.member_id = member_id
                                updated_count += 1
                            if not existing_recruiter.public_identifier and pub_id:
                                existing_recruiter.public_identifier = pub_id
                                updated_count += 1
                            if not existing_recruiter.current_role and job_title:
                                existing_recruiter.current_role = job_title
                                updated_count += 1

                            intern.recruiter_id = existing_recruiter.id
                            # If Company exists, link it
                            if intern.company_id and not existing_recruiter.company_id:
                                existing_recruiter.company_id = intern.company_id

                        else:
                            # 5. Entity Creation
                            new_recruiter = Recruiter(
                                company_id=intern.company_id,
                                name=name,
                                linkedin_profile_url=linkedin_url,
                                current_role=job_title,
                                public_identifier=pub_id,
                                member_id=member_id,
                            )
                            db.add(new_recruiter)
                            await db.flush()
                            intern.recruiter_id = new_recruiter.id
                            created_count += 1

                        # Success
                        intern.recruiter_status = ProcessingStatus.PROCESSED

                    except ValueError as ve:
                        # Validation Error
                        failed_count += 1
                        intern.recruiter_status = ProcessingStatus.FAILED
                        await self._log_error(
                            db,
                            f"Validation Error on Internship {intern.id}: {str(ve)}",
                            LogLevel.WARN,
                        )
                    except Exception as e:
                        # Unhandled parsing Error
                        failed_count += 1
                        intern.recruiter_status = ProcessingStatus.FAILED
                        await self._log_error(
                            db,
                            f"Extraction Error on Internship {intern.id}: {str(e)}",
                            LogLevel.ERROR,
                        )

                await db.commit()

            except Exception as e:
                logger.error(f"Recruiter batch processing failed: {e}")
            finally:
                recruiter_metrics.status = "Idle"
                duration = time.time() - start_time
                recruiter_metrics.record_run(
                    processed_count,
                    created_count,
                    updated_count,
                    merged_count,
                    failed_count,
                    duration,
                )

        return processed_count

    async def get_queue_size(self) -> int:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(func.count())
                .select_from(Internship)
                .where(Internship.recruiter_status == ProcessingStatus.PENDING)
            )
            return result.scalar() or 0

    async def _log_error(self, db: AsyncSession, message: str, level: LogLevel):
        log = SystemLog(
            log_level=level, module_name="RecruiterExtractor", message=message
        )
        db.add(log)
