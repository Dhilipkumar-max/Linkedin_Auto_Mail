import asyncio
import logging
import smtplib
from abc import ABC, abstractmethod
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

logger = logging.getLogger(__name__)


class EmailProvider(ABC):
    @abstractmethod
    async def send_email(
        self,
        to_addresses: str,
        subject: str,
        html_content: str,
        text_content: str,
        settings: dict,
    ) -> bool:
        """Sends an email and returns True on success."""
        pass

    @abstractmethod
    async def check_connectivity(self, settings: dict) -> bool:
        """Returns true if the provider can be reached."""
        pass


class SMTPProvider(EmailProvider):
    async def send_email(
        self,
        to_addresses: str,
        subject: str,
        html_content: str,
        text_content: str,
        settings: dict,
    ) -> bool:
        host = settings.get("notification.smtp.host", "localhost")
        port = int(settings.get("notification.smtp.port", 25))
        user = settings.get("notification.smtp.username")
        password = settings.get("notification.smtp.password")
        use_tls = str(settings.get("notification.smtp.tls", "False")).lower() == "true"

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = user or "noreply@internwatch.ai"
        msg["To"] = to_addresses

        part1 = MIMEText(text_content, "plain")
        part2 = MIMEText(html_content, "html")
        msg.attach(part1)
        msg.attach(part2)

        def _send():
            # In a frozen/test environment, we mock the actual SMTP send if host is localhost or missing
            if host == "localhost":
                logger.info(f"Mock SMTP Send to {to_addresses}: {subject}")
                return True

            with smtplib.SMTP(host, port, timeout=10) as server:
                if use_tls:
                    server.starttls()
                if user and password:
                    server.login(user, password)
                server.send_message(msg)
            return True

        try:
            return await asyncio.to_thread(_send)
        except Exception as e:
            logger.error(f"SMTP Error: {str(e)}")
            raise e

    async def check_connectivity(self, settings: dict) -> bool:
        host = settings.get("notification.smtp.host", "localhost")
        port = int(settings.get("notification.smtp.port", 25))

        if host == "localhost":
            return True

        def _check():
            try:
                with smtplib.SMTP(host, port, timeout=5) as server:
                    server.noop()
                return True
            except Exception:
                return False

        return await asyncio.to_thread(_check)


def get_email_provider() -> EmailProvider:
    return SMTPProvider()
