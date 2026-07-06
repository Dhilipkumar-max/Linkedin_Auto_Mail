import logging
import os
from typing import Optional

from playwright.async_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    async_playwright,
)

from app.services.linkedin.providers.base import BrowserProvider
from app.services.settings import config_cache

logger = logging.getLogger(__name__)


class PlaywrightProvider(BrowserProvider):
    def __init__(self):
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    async def start(self, state_file_path: str = None) -> Page:
        if self.page:
            return self.page

        logger.info("Initializing Playwright provider...")

        headless_str = config_cache.get("linkedin.browser.headless", "true")
        headless = str(headless_str).lower() == "true"

        user_agent = config_cache.get(
            "linkedin.browser.user_agent",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        )

        viewport_str = config_cache.get("linkedin.browser.viewport", "1920x1080")
        try:
            width, height = map(int, viewport_str.split("x"))
            viewport = {"width": width, "height": height}
        except Exception:
            viewport = {"width": 1920, "height": 1080}

        locale = config_cache.get("linkedin.browser.locale", "en-US")
        timezone = config_cache.get("linkedin.browser.timezone", "America/New_York")

        launch_args_str = config_cache.get("linkedin.browser.launch_arguments", "")
        args = launch_args_str.split(",") if launch_args_str else []

        self.playwright = await async_playwright().start()

        self.browser = await self.playwright.chromium.launch(
            headless=headless, args=args
        )

        context_args = {
            "user_agent": user_agent,
            "viewport": viewport,
            "locale": locale,
            "timezone_id": timezone,
        }

        if state_file_path and os.path.exists(state_file_path):
            logger.info(f"Loading browser state from {state_file_path}")
            context_args["storage_state"] = state_file_path

        self.context = await self.browser.new_context(**context_args)
        self.page = await self.context.new_page()
        logger.info("Playwright provider initialized successfully.")
        return self.page

    async def stop(self, state_file_path: str = None):
        logger.info("Shutting down Playwright provider...")
        if self.context and state_file_path:
            # Save storage state securely to local filesystem
            os.makedirs(os.path.dirname(state_file_path), exist_ok=True)
            await self.context.storage_state(path=state_file_path)
            logger.info(f"Saved browser state to {state_file_path}")

        if self.page:
            await self.page.close()
            self.page = None

        if self.context:
            await self.context.close()
            self.context = None

        if self.browser:
            await self.browser.close()
            self.browser = None

        if self.playwright:
            await self.playwright.stop()
            self.playwright = None

        logger.info("Provider shutdown complete.")

    async def get_page(self) -> Optional[Page]:
        return self.page
