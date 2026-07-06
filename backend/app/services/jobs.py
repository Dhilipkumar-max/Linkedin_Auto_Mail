import asyncio
import logging
import time
from functools import wraps

from sqlalchemy import delete, desc, select

from app.db.session import AsyncSessionLocal
from app.models.scheduler import JobHistory
from app.services.settings import config_cache

logger = logging.getLogger(__name__)

# Circuit breaker state
# key: job_name, value: consecutive failures
job_failures = {}


def job_logger_wrapper(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        job_name = func.__name__

        circuit_breaker_threshold = int(
            config_cache.get("scheduler.circuit_breaker_threshold", 3)
        )
        if job_failures.get(job_name, 0) >= circuit_breaker_threshold:
            logger.warning(f"Job {job_name} bypassed due to circuit breaker tripped.")
            return None

        retry_count = 0
        max_retries = int(config_cache.get("scheduler.retry_attempts", 3))
        timeout = int(config_cache.get("scheduler.job_timeout", 300))

        while True:
            start_time = time.time()
            try:
                # Execution with configurable timeout
                result = await asyncio.wait_for(func(*args, **kwargs), timeout=timeout)
                duration = time.time() - start_time

                # Reset circuit breaker
                job_failures[job_name] = 0

                # Persist Job History
                from datetime import datetime, timezone
                async with AsyncSessionLocal() as db:
                    history = JobHistory(
                        job_name=job_name,
                        start_time=datetime.fromtimestamp(start_time, tz=timezone.utc),
                        end_time=datetime.fromtimestamp(start_time + duration, tz=timezone.utc),
                        duration=duration,
                        status="SUCCESS",
                        retries=retry_count,
                    )
                    db.add(history)
                    await db.commit()

                logger.info(
                    f"Job {job_name} finished",
                    extra={
                        "job_name": job_name,
                        "duration": duration,
                        "result": "SUCCESS",
                        "retry_count": retry_count,
                    },
                )
                return result

            except Exception as e:
                duration = time.time() - start_time
                error_msg = str(e)

                logger.error(
                    f"Job {job_name} failed",
                    extra={
                        "job_name": job_name,
                        "duration": duration,
                        "result": "FAILED",
                        "error_message": error_msg,
                        "retry_count": retry_count,
                    },
                )

                if retry_count < max_retries:
                    retry_count += 1
                    await asyncio.sleep(2)
                else:
                    # Trip circuit breaker logic
                    job_failures[job_name] = job_failures.get(job_name, 0) + 1

                    # Persist Failure History
                    from datetime import datetime, timezone
                    async with AsyncSessionLocal() as db:
                        history = JobHistory(
                            job_name=job_name,
                            start_time=datetime.fromtimestamp(start_time, tz=timezone.utc),
                            end_time=datetime.fromtimestamp(start_time + duration, tz=timezone.utc),
                            duration=duration,
                            status="FAILED",
                            retries=retry_count,
                            error_message=error_msg,
                        )
                        db.add(history)
                        await db.commit()

                    raise e

    return wrapper


@job_logger_wrapper
async def system_health_check_job():
    logger.info("System health check executed.")


@job_logger_wrapper
async def configuration_refresh_job():
    # Cache reload natively
    async with AsyncSessionLocal() as db:
        await config_cache.reload(db)
    logger.info("Configuration refresh executed.")


@job_logger_wrapper
async def linkedin_monitor_job():
    from app.services.linkedin.discovery import OpportunityDiscoveryService
    logger.info("Starting LinkedIn Monitor Job...")
    
    discovery_service = OpportunityDiscoveryService()
    run_id = await discovery_service.run_discovery()
    # Since run_discovery spawns a background task, we'll await the workflow directly here for the job history to capture it
    await discovery_service._execute_discovery_workflow(run_id)
    logger.info(f"LinkedIn Monitor Job completed successfully for run {run_id}")


@job_logger_wrapper
async def cleanup_task_job():
    logger.info("Cleanup task executed.")
    # Prune JobHistory, keeping only latest 1000 total (or per job, assuming total)
    async with AsyncSessionLocal() as db:
        # Find 1000th newest record
        result = await db.execute(
            select(JobHistory.created_at)
            .order_by(desc(JobHistory.created_at))
            .offset(999)
            .limit(1)
        )
        cutoff_date = result.scalars().first()
        if cutoff_date:
            await db.execute(
                delete(JobHistory).where(JobHistory.created_at < cutoff_date)
            )
            await db.commit()


@job_logger_wrapper
async def database_backup_job():
    logger.info("Database Backup placeholder executed.")

@job_logger_wrapper
async def parser_monitor_job():
    from app.services.parser.pipeline import ParserPipelineService
    service = ParserPipelineService()
    await service.process_batch()
    
@job_logger_wrapper
async def recruiter_extraction_job():
    from app.services.recruiter.pipeline import RecruiterPipelineService
    service = RecruiterPipelineService()
    await service.process_batch()
    
@job_logger_wrapper
async def ai_enrichment_job():
    from app.services.ai.pipeline import AIEnrichmentService
    service = AIEnrichmentService()
    await service.process_batch()
    
@job_logger_wrapper
async def notification_job():
    from app.services.notifications.pipeline import NotificationPipelineService
    service = NotificationPipelineService()
    await service.process_batch()
    
@job_logger_wrapper
async def daily_digest_job():
    # Placeholder for daily digest logic
    pass
    
@job_logger_wrapper
async def weekly_digest_job():
    # Placeholder for weekly digest logic
    pass
    
def reset_circuit_breaker(job_name: str):
    if job_name in job_failures:
        job_failures[job_name] = 0
