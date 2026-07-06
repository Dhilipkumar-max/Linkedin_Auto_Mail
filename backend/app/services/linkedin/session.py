import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.models.linkedin import LinkedInSession, SessionStatus
from app.schemas.linkedin import LinkedInSessionHealth, ValidationResult
from app.services.linkedin.health import SessionHealthService
from app.services.linkedin.providers.playwright import PlaywrightProvider
from app.services.settings import config_cache

logger = logging.getLogger(__name__)

# Hardcoded storage path as agreed
STATE_FILE_PATH = "backend/data/sessions/state.json"


class LinkedInSessionManager:
    _instance = None
    _lock = asyncio.Lock()

    def __init__(self):
        self.provider = PlaywrightProvider()
        self.is_running = False

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = LinkedInSessionManager()
        return cls._instance

    async def _get_active_session_record(
        self, db: AsyncSession
    ) -> Optional[LinkedInSession]:
        result = await db.execute(
            select(LinkedInSession).order_by(LinkedInSession.created_at.desc()).limit(1)
        )
        return result.scalars().first()

    async def get_health(self) -> LinkedInSessionHealth:
        async with AsyncSessionLocal() as db:
            record = await self._get_active_session_record(db)
            if not record:
                return LinkedInSessionHealth(
                    id="none",
                    current_status=SessionStatus.UNKNOWN,
                    created_time=datetime.utcnow(),
                    last_validation=None,
                    last_activity=None,
                    last_reload_time=None,
                    total_active_time=0,
                    validation_count=0,
                    failure_count=0,
                )
            return LinkedInSessionHealth(
                id=str(record.id),
                current_status=record.current_status,
                created_time=record.created_time,
                last_validation=record.last_validation,
                last_activity=record.last_activity,
                last_reload_time=record.last_reload_time,
                total_active_time=record.total_active_time,
                validation_count=record.validation_count,
                failure_count=record.failure_count,
            )

    async def start_session(self):
        if self.is_running:
            raise RuntimeError("Browser session is already running.")

        async with self._lock:
            if self.is_running:
                raise RuntimeError("Browser session is already running.")

            logger.info("Starting LinkedIn session...")

            # Check maximum lifetime
            async with AsyncSessionLocal() as db:
                record = await self._get_active_session_record(db)
                if not record:
                    record = LinkedInSession(state_file_path=STATE_FILE_PATH)
                    db.add(record)
                    await db.commit()
                else:
                    max_lifetime = int(
                        config_cache.get("linkedin.session.max_lifetime_hours", 24)
                    )
                    if datetime.utcnow() - record.created_time > timedelta(
                        hours=max_lifetime
                    ):
                        logger.info(
                            "Session exceeds max lifetime. Creating new session."
                        )
                        record = LinkedInSession(state_file_path=STATE_FILE_PATH)
                        db.add(record)
                        await db.commit()

            await self.provider.start(state_file_path=STATE_FILE_PATH)
            self.is_running = True
            logger.info("LinkedIn session started.")

    async def stop_session(self):
        if not self.is_running:
            return

        async with self._lock:
            if not self.is_running:
                return

            logger.info("Stopping LinkedIn session...")
            await self.provider.stop(state_file_path=STATE_FILE_PATH)
            self.is_running = False

            # Record last activity and active time
            async with AsyncSessionLocal() as db:
                record = await self._get_active_session_record(db)
                if record:
                    now = datetime.utcnow()
                    if record.last_activity:
                        record.total_active_time += int(
                            (now - record.last_activity).total_seconds()
                        )
                    record.last_activity = now
                    await db.commit()

            logger.info("LinkedIn session stopped.")

    async def validate_session(self) -> ValidationResult:
        if not self.is_running:
            raise RuntimeError("Browser is not running. Call start_session first.")

        # Recovery workflow
        # Attempt 1
        result = await self._run_validation_logic()
        if result.status == SessionStatus.VALID:
            return result

        logger.warning(f"Validation failed (Attempt 1): {result.status}. Retrying...")

        # Attempt 2
        result2 = await self._run_validation_logic()
        if result2.status == SessionStatus.VALID:
            return result2

        logger.warning(
            f"Validation failed (Attempt 2): {result2.status}. Reloading session..."
        )

        # Reload
        await self.stop_session()
        await self.start_session()

        async with AsyncSessionLocal() as db:
            record = await self._get_active_session_record(db)
            if record:
                record.last_reload_time = datetime.utcnow()
                await db.commit()

        # Attempt 3
        result3 = await self._run_validation_logic()
        if result3.status != SessionStatus.VALID:
            logger.error(
                f"Validation failed after reload (Attempt 3): {result3.status}."
            )

        return result3

    async def _run_validation_logic(self) -> ValidationResult:
        async with self._lock:
            page = await self.provider.get_page()
            if not page:
                raise RuntimeError("Browser page not found.")

            status, confidence = await SessionHealthService.validate_session(page)

            async with AsyncSessionLocal() as db:
                record = await self._get_active_session_record(db)
                if not record:
                    record = LinkedInSession(state_file_path=STATE_FILE_PATH)
                    db.add(record)

                record.current_status = status
                record.last_validation = datetime.utcnow()
                record.last_activity = datetime.utcnow()
                record.validation_count += 1

                if status not in [SessionStatus.VALID]:
                    record.failure_count += 1

                await db.commit()

            return ValidationResult(status=status, confidence_score=confidence)

    async def reload_session(self):
        logger.info("Reloading session...")
        await self.stop_session()
        await self.start_session()
        await self.validate_session()

    async def delete_session(self):
        logger.info("Deleting session...")
        await self.stop_session()
        import os

        if os.path.exists(STATE_FILE_PATH):
            os.remove(STATE_FILE_PATH)
        logger.info("Session state file deleted.")


session_manager = LinkedInSessionManager.get_instance()
