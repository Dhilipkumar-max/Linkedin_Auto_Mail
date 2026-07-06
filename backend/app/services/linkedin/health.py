import asyncio
import logging
from typing import Tuple

from playwright.async_api import Page

from app.models.linkedin import SessionStatus

logger = logging.getLogger(__name__)


class SessionHealthService:
    @staticmethod
    async def validate_session(page: Page) -> Tuple[SessionStatus, int]:
        logger.info("Validating LinkedIn session health...")
        confidence = 0
        try:
            response = await page.goto(
                "https://www.linkedin.com/feed/",
                wait_until="domcontentloaded",
                timeout=30000,
            )

            # Check for Captcha / Security check
            if (
                "checkpoint/challenge" in page.url
                or await page.locator("text=security check").count() > 0
            ):
                logger.warning("CAPTCHA or security challenge detected.")
                return SessionStatus.CAPTCHA_DETECTED, 100

            # Check for Login page indicators
            if (
                "login" in page.url
                or "signup" in page.url
                or await page.locator("#session_key").count() > 0
            ):
                logger.info("Session requires login. (Expired or missing cookies)")
                return SessionStatus.LOGIN_REQUIRED, 100

            # Multiple checks for VALID state
            if await page.locator("#global-nav").count() > 0:
                confidence += 40
            if await page.locator(".feed-identity-module").count() > 0:
                confidence += 30
            if await page.locator(".global-nav__me-photo").count() > 0:
                confidence += 30

            if confidence >= 40:
                logger.info(f"Session is VALID. Confidence: {confidence}")
                return SessionStatus.VALID, confidence

            # If redirected somewhere else weirdly, treat as expired if it looks like a guest page
            if "guest" in page.url:
                logger.info("Guest page detected. Session EXPIRED.")
                return SessionStatus.EXPIRED, 100

            logger.warning("Unknown session state.")
            return SessionStatus.UNKNOWN, confidence

        except asyncio.TimeoutError:
            logger.error("Timeout during session validation.")
            return SessionStatus.UNKNOWN, 0
        except Exception as e:
            logger.error(f"Error validating session: {e}")
            return SessionStatus.UNKNOWN, 0
