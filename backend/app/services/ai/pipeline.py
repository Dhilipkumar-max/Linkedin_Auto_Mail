import hashlib
import json
import logging
import time

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import AsyncSessionLocal
from app.models.entities import Internship, LogLevel, ProcessingStatus, SystemLog
from app.services.ai.metrics import ai_metrics
from app.services.ai.providers import get_provider
from app.services.settings import config_cache

logger = logging.getLogger(__name__)


class AIEnrichmentService:
    def _generate_prompt(self, internship: Internship) -> str:
        raw_text = internship.raw_post.raw_text if internship.raw_post else ""
        return f"Extract attributes for Internship ID: {internship.id}. Raw Text: {raw_text}"

    def _hash_prompt(self, prompt: str) -> str:
        return hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    async def process_batch(self):
        ai_metrics.status = "Running"
        batch_size = int(config_cache.get("ai.batch_size", 20))
        max_retries = int(config_cache.get("ai.retry_count", 3))
        provider_name = config_cache.get("ai.provider", "mistral")

        provider = get_provider(provider_name)
        processed_count = 0

        async with AsyncSessionLocal() as db:
            try:
                # 1. Fetch PENDING records
                query = (
                    select(Internship)
                    .options(selectinload(Internship.raw_post))
                    .where(Internship.ai_status == ProcessingStatus.PENDING)
                    .limit(batch_size)
                )
                result = await db.execute(query)
                internships = result.scalars().all()

                if not internships:
                    ai_metrics.status = "Idle"
                    return 0

                # Mark as PROCESSING immediately
                for intern in internships:
                    intern.ai_status = ProcessingStatus.PROCESSING
                await db.commit()

                processed_count = len(internships)

                for intern in internships:
                    prompt = self._generate_prompt(intern)
                    prompt_hash = self._hash_prompt(prompt)

                    # Cache Check
                    if intern.ai_prompt_hash == prompt_hash and intern.short_summary:
                        # We already processed this exact prompt successfully. Skip.
                        ai_metrics.record_success(0.0, 0, 0.0, 0, cache_hit=True)
                        intern.ai_status = ProcessingStatus.PROCESSED
                        continue

                    success = False
                    retries = 0
                    start_time = time.time()

                    while retries <= max_retries and not success:
                        try:
                            # 2. Enrich via AI Provider
                            output, tokens, cost = await provider.enrich(
                                prompt, config_cache.get_all()
                            )

                            # 3. Validation & Application
                            # Strict Rules: MUST NOT modify Company, URLs, Recruiter, Location, Title
                            # Pydantic schema (AIEnrichmentOutput) automatically prevents this since those fields are absent.

                            intern.short_summary = output.short_summary
                            intern.category = output.category
                            intern.required_skills = json.dumps(output.required_skills)
                            intern.preferred_skills = json.dumps(
                                output.preferred_skills
                            )
                            intern.technology_stack = json.dumps(
                                output.technology_stack
                            )
                            intern.work_mode = output.work_mode
                            intern.experience_level = output.experience_level
                            intern.confidence_score = output.confidence_score
                            intern.reasoning_summary = output.reasoning_summary

                            # Do not overwrite opportunity_score if already set by some core logic, unless explicitly requested.
                            # The prompt says "Output: Update Internship with AI enrichment... Generate Opportunity Score".
                            intern.opportunity_score = output.opportunity_score

                            intern.ai_prompt_hash = prompt_hash
                            intern.ai_status = ProcessingStatus.PROCESSED
                            success = True

                            latency = time.time() - start_time
                            ai_metrics.record_success(
                                latency, tokens, cost, retries, cache_hit=False
                            )

                            # Log success info (NO raw prompts)
                            await self._log_info(
                                db,
                                f"Enriched {intern.id}. Latency: {latency:.2f}s, Tokens: {tokens}, Cost: ${cost:.6f}",
                            )

                        except Exception as e:
                            retries += 1
                            if retries > max_retries:
                                intern.ai_status = ProcessingStatus.FAILED
                                latency = time.time() - start_time
                                ai_metrics.record_failure(latency, retries)
                                await self._log_error(
                                    db,
                                    f"AI Enrichment exhausted retries on {intern.id}. Error: {str(e)}",
                                    LogLevel.ERROR,
                                )

                await db.commit()

            except Exception as e:
                logger.error(f"AI batch processing failed: {e}")
            finally:
                ai_metrics.status = "Idle"

        return processed_count

    async def get_queue_size(self) -> int:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(func.count())
                .select_from(Internship)
                .where(Internship.ai_status == ProcessingStatus.PENDING)
            )
            return result.scalar() or 0

    async def _log_error(self, db: AsyncSession, message: str, level: LogLevel):
        log = SystemLog(log_level=level, module_name="AIEnrichment", message=message)
        db.add(log)

    async def _log_info(self, db: AsyncSession, message: str):
        log = SystemLog(
            log_level=LogLevel.INFO, module_name="AIEnrichment", message=message
        )
        db.add(log)
