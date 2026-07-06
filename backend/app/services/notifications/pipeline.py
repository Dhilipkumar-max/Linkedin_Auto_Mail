import logging
import time

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import AsyncSessionLocal
from app.models.entities import (
    EmailLog,
    Internship,
    InternshipStatus,
    LogLevel,
    Notification,
    ProcessingStatus,
    SystemLog,
)
from app.services.notifications.metrics import notification_metrics
from app.services.notifications.providers import get_email_provider
from app.services.notifications.templates import build_immediate_notification
from app.services.settings import config_cache

logger = logging.getLogger(__name__)


class NotificationPipelineService:
    async def process_batch(self):
        if (
            str(config_cache.get("notification.enabled.immediate", "True")).lower()
            != "true"
        ):
            return 0

        notification_metrics.status = "Running"
        opportunity_threshold = int(
            config_cache.get("notification.opportunity_threshold", 75)
        )
        max_retries = int(config_cache.get("notification.retry_count", 3))
        recipients = config_cache.get(
            "notification.recipients", "admin@internwatch.test"
        )

        provider = get_email_provider()
        processed_count = 0
        sent_count = 0

        async with AsyncSessionLocal() as db:
            try:
                # 1. Fetch eligible records
                query = (
                    select(Internship)
                    .options(
                        selectinload(Internship.company),
                        selectinload(Internship.recruiter),
                        selectinload(Internship.raw_post),
                    )
                    .where(
                        and_(
                            Internship.status == InternshipStatus.NEW,
                            Internship.ai_status == ProcessingStatus.PROCESSED,
                            Internship.notification_status == ProcessingStatus.PENDING,
                        )
                    )
                    .limit(50)
                )
                result = await db.execute(query)
                internships = result.scalars().all()

                if not internships:
                    notification_metrics.status = "Idle"
                    return 0, 0

                processed_count = len(internships)

                for intern in internships:
                    # Threshold Check
                    score = intern.opportunity_score or 0
                    if score < opportunity_threshold:
                        # Mark PROCESSED but do not send
                        intern.notification_status = ProcessingStatus.PROCESSED
                        continue

                    # Duplicate Detection
                    dup_query = select(Notification).where(
                        and_(
                            Notification.internship_id == intern.id,
                            Notification.notification_type == "IMMEDIATE",
                        )
                    )
                    dup_res = await db.execute(dup_query)
                    existing = dup_res.scalars().first()

                    if existing and existing.status in [ProcessingStatus.PROCESSED, ProcessingStatus.PROCESSING]:
                        notification_metrics.record_duplicate_prevented()
                        intern.notification_status = ProcessingStatus.PROCESSED
                        continue

                    if not existing:
                        existing = Notification(
                            internship_id=intern.id,
                            recipient_role="ADMIN",
                            notification_type="IMMEDIATE",
                            retry_count=0
                        )
                        db.add(existing)
                        await db.flush()

                    # State lock
                    existing.status = ProcessingStatus.PROCESSING
                    intern.notification_status = ProcessingStatus.PROCESSING
                    await db.commit()

                    # Prepare Template Data
                    comp_name = (
                        intern.company.name if intern.company else "Unknown Company"
                    )
                    rec_name = (
                        intern.recruiter.name
                        if intern.recruiter
                        else "Unknown Recruiter"
                    )
                    rec_title = (
                        intern.recruiter.current_role if intern.recruiter else ""
                    )
                    rec_link = (
                        intern.recruiter.linkedin_profile_url
                        if intern.recruiter
                        else "#"
                    )
                    linkedin_url = intern.raw_post.linkedin_post_url if intern.raw_post else "#"

                    data = {
                        "title": intern.title,
                        "company": comp_name,
                        "location": intern.location or "Unknown",
                        "recruiter_name": rec_name,
                        "recruiter_title": rec_title,
                        "summary": intern.short_summary,
                        "opportunity_score": score,
                        "confidence_score": intern.confidence_score or 0,
                        "apply_link": intern.apply_link or "#",
                        "linkedin_url": linkedin_url,
                        "recruiter_linkedin": rec_link,
                    }

                    html, text = build_immediate_notification(data)
                    subject = (
                        f"New High-Value Internship: {intern.title} at {comp_name}"
                    )

                    # Dispatch & Retries
                    success = False
                    retries = existing.retry_count
                    start_time = time.time()

                    while retries <= max_retries and not success:
                        try:
                            await provider.send_email(
                                recipients, subject, html, text, config_cache.get_all()
                            )
                            success = True

                            latency = time.time() - start_time
                            notification_metrics.record_success(
                                latency, retries, "IMMEDIATE"
                            )

                            existing.status = ProcessingStatus.PROCESSED
                            existing.retry_count = retries
                            import datetime

                            existing.sent_at = datetime.datetime.utcnow()
                            intern.notification_status = ProcessingStatus.PROCESSED
                            sent_count += 1

                            # Log to EmailLog (No passwords logged)
                            log = EmailLog(
                                recipient=recipients,
                                subject=subject,
                                delivery_status="SUCCESS",
                            )
                            db.add(log)

                        except Exception as e:
                            retries += 1
                            existing.retry_count = retries
                            existing.error_message = str(e)

                            if retries > max_retries:
                                existing.status = ProcessingStatus.FAILED
                                intern.notification_status = ProcessingStatus.FAILED
                                latency = time.time() - start_time
                                notification_metrics.record_failure(latency, retries)

                                log = EmailLog(
                                    recipient=recipients,
                                    subject=subject,
                                    delivery_status="FAILED",
                                    error_message=str(e),
                                )
                                db.add(log)
                                await self._log_error(
                                    db,
                                    f"Notification failed for Internship {intern.id}: {str(e)}",
                                    LogLevel.ERROR,
                                )

                    await db.commit()

            except Exception as e:
                logger.error(f"Notification batch processing failed: {e}")
            finally:
                notification_metrics.status = "Idle"

        return processed_count, sent_count

    async def resend_notification(self, internship_id: str):
        async with AsyncSessionLocal() as db:
            query = select(Internship).where(Internship.id == internship_id)
            res = await db.execute(query)
            intern = res.scalars().first()
            if not intern:
                raise ValueError("Internship not found")
            intern.notification_status = ProcessingStatus.PENDING

            notif_query = select(Notification).where(
                and_(
                    Notification.internship_id == internship_id,
                    Notification.notification_type == "IMMEDIATE",
                )
            )
            res = await db.execute(notif_query)
            notif = res.scalars().first()
            if notif:
                notif.status = ProcessingStatus.PENDING
                notif.retry_count = 0
                notif.error_message = None

            await db.commit()

    async def get_history(self, limit: int = 50):
        async with AsyncSessionLocal() as db:
            query = select(EmailLog).order_by(EmailLog.created_at.desc()).limit(limit)
            result = await db.execute(query)
            return result.scalars().all()

    async def get_queue_size(self) -> int:
        async with AsyncSessionLocal() as db:
            from sqlalchemy import func

            result = await db.execute(
                select(func.count())
                .select_from(Internship)
                .where(
                    and_(
                        Internship.status == InternshipStatus.NEW,
                        Internship.ai_status == ProcessingStatus.PROCESSED,
                        Internship.notification_status == ProcessingStatus.PENDING,
                    )
                )
            )
            return result.scalar() or 0

    async def _log_error(self, db: AsyncSession, message: str, level: LogLevel):
        log = SystemLog(
            log_level=level, module_name="NotificationEngine", message=message
        )
        db.add(log)
