import asyncio
import logging
import uuid
from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.scheduler import SystemLock
from app.schemas.scheduler import JobInfo
from app.services.jobs import (
    cleanup_task_job,
    configuration_refresh_job,
    database_backup_job,
    linkedin_monitor_job,
    system_health_check_job,
    parser_monitor_job,
    recruiter_extraction_job,
    ai_enrichment_job,
    notification_job,
    daily_digest_job,
    weekly_digest_job,
)
from app.services.settings import config_cache

logger = logging.getLogger(__name__)


class SchedulerManager:
    _instance = None

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.last_execution = None
        self.jobs_executed = 0
        self.jobs_failed = 0
        self.total_runtime = 0.0
        self.start_time = None
        self.lock_owner_id = str(uuid.uuid4())
        self.lock_task = None
        self._setup_listeners()

    def _setup_listeners(self):
        from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED

        def listener(event):
            self.last_execution = datetime.now()
            self.jobs_executed += 1
            # Assuming duration is available if we calculate it, but our wrapper does the logging.
            # For simplicity, we just track executed vs failed here.
            if event.exception:
                self.jobs_failed += 1

        self.scheduler.add_listener(listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = SchedulerManager()
        return cls._instance

    async def _acquire_lock_loop(self):
        while True:
            try:
                async with AsyncSessionLocal() as db:
                    now = datetime.now()
                    lock = await db.execute(
                        select(SystemLock).where(
                            SystemLock.lock_name == "scheduler_master"
                        )
                    )
                    lock = lock.scalars().first()

                    if lock is None:
                        # Create lock
                        new_lock = SystemLock(
                            lock_name="scheduler_master",
                            owner_id=self.lock_owner_id,
                            expires_at=now + timedelta(seconds=30),
                        )
                        db.add(new_lock)
                        await db.commit()
                        if self.scheduler.state == 2:  # Paused
                            self.scheduler.resume()
                    elif lock.owner_id == self.lock_owner_id:
                        # Renew lock
                        lock.expires_at = now + timedelta(seconds=30)
                        await db.commit()
                    elif lock.expires_at < now:
                        # Steal expired lock
                        lock.owner_id = self.lock_owner_id
                        lock.expires_at = now + timedelta(seconds=30)
                        await db.commit()
                        if self.scheduler.state == 2:
                            self.scheduler.resume()
                    else:
                        # Lock held by someone else, pause our scheduler
                        if self.scheduler.state != 2:
                            self.scheduler.pause()

            except Exception as e:
                logger.error(f"Error acquiring scheduler lock: {e}")

            await asyncio.sleep(10)

    def start(self):
        if not self.scheduler.running:
            self.start_time = datetime.now()
            self.scheduler.start()
            self.lock_task = asyncio.create_task(self._acquire_lock_loop())

    async def stop(self):
        if self.scheduler.running:
            # Graceful shutdown with timeout
            if self.lock_task:
                self.lock_task.cancel()
            timeout = config_cache.get("scheduler.job_timeout", 15)
            logger.info(
                f"Shutting down scheduler. Waiting up to {timeout}s for jobs to finish."
            )

            # APScheduler shutdown waits for all jobs to finish if wait=True
            # We can use wait_for to enforce the timeout on the wait.
            # wait=True in asyncio scheduler blocks the event loop unless we run it in an executor or it natively awaits.
            # Actually, AsyncIOScheduler shutdown(wait=True) is not async, it can't be awaited easily without run_in_executor.
            # For asyncio, we just wait=False and manually wait for jobs to finish.
            self.scheduler.shutdown(wait=False)

            start_wait = datetime.now()
            while (
                self.scheduler.get_jobs()
                and (datetime.now() - start_wait).total_seconds() < timeout
            ):
                # wait until jobs clear out
                has_running = False
                for job in self.scheduler.get_jobs():
                    # check if running instances exist
                    pass  # APScheduler doesn't easily expose active instances count, assume shutdown(wait=False) stops triggers, and we just wait.
                await asyncio.sleep(1)

    def pause(self):
        self.scheduler.pause()

    def resume(self):
        self.scheduler.resume()

    def get_jobs(self) -> list[JobInfo]:
        jobs = self.scheduler.get_jobs()
        return [
            JobInfo(
                id=job.id,
                name=job.name,
                next_run_time=job.next_run_time,
                is_paused=job.next_run_time is None,
            )
            for job in jobs
        ]

    def get_status(self) -> dict:
        uptime = (
            (datetime.now() - self.start_time).total_seconds() if self.start_time else 0
        )
        success_rate = (
            ((self.jobs_executed - self.jobs_failed) / self.jobs_executed * 100)
            if self.jobs_executed > 0
            else 100.0
        )

        return {
            "running": self.scheduler.running,
            "paused": self.scheduler.state == 2,
            "jobs_registered": len(self.scheduler.get_jobs()),
            "last_execution": (
                self.last_execution.isoformat() if self.last_execution else None
            ),
            "metrics": {
                "jobs_executed": self.jobs_executed,
                "jobs_failed": self.jobs_failed,
                "success_rate": round(success_rate, 2),
                "uptime_seconds": int(uptime),
            },
        }

    async def register_jobs(self):
        async with AsyncSessionLocal() as db:
            await config_cache.reload(db)

        jobs = [
            ("system_health_check", system_health_check_job),
            ("configuration_refresh", configuration_refresh_job),
            ("linkedin_monitor", linkedin_monitor_job),
            ("cleanup_task", cleanup_task_job),
            ("database_backup", database_backup_job),
            ("parser_monitor", parser_monitor_job),
            ("recruiter_extractor", recruiter_extraction_job),
            ("ai_enrichment", ai_enrichment_job),
            ("notification", notification_job),
            ("daily_digest", daily_digest_job),
            ("weekly_digest", weekly_digest_job),
        ]

        for job_id, func in jobs:
            cron_expr = config_cache.get(f"scheduler.{job_id}.cron")
            if not cron_expr:
                raise ValueError(
                    f"Missing required configuration: scheduler.{job_id}.cron"
                )

            parts = cron_expr.split()
            if len(parts) == 5:
                trigger = CronTrigger(
                    minute=parts[0],
                    hour=parts[1],
                    day=parts[2],
                    month=parts[3],
                    day_of_week=parts[4],
                )
            else:
                raise ValueError(f"Invalid cron format for {job_id}")

            existing = self.scheduler.get_job(job_id)
            if existing:
                existing.modify(trigger=trigger)
            else:
                self.scheduler.add_job(
                    func,
                    trigger=trigger,
                    id=job_id,
                    name=job_id,
                    max_instances=1,
                    coalesce=True,
                )

    async def run_job_now(self, job_id: str):
        job = self.scheduler.get_job(job_id)
        if job:
            # Prevent duplicate manual executions if already running
            # APScheduler handles max_instances=1, but to explicitly throw an error:
            # We can check if it's currently due or running. APScheduler hides running instances.
            # We just set next_run_time. If max_instances is hit, it coalesces or skips.
            # To enforce no queuing:
            now = datetime.now(job.next_run_time.tzinfo if job.next_run_time else None)
            if job.next_run_time and job.next_run_time <= now + timedelta(seconds=1):
                # Likely already running or just about to.
                raise RuntimeError(f"Job {job_id} is already running or queued.")

            job.modify(next_run_time=datetime.now())
        else:
            raise ValueError("Job not found")


scheduler_manager = SchedulerManager.get_instance()
