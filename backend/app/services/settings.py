import re
from typing import Any, List, Optional

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.settings import SettingCategory, SystemSetting
from app.models.user import User
from app.repositories.settings import settings_repo
from app.core.config import get_settings

app_settings = get_settings()

DEFAULT_SETTINGS = [
    {
        "key": "linkedin.search_interval",
        "value": 3600,
        "category": SettingCategory.LINKEDIN,
        "description": "Search interval in seconds",
        "default_value": 3600,
        "validation_rules": {"type": "int", "min": 60, "max": 86400},
    },
    {
        "key": "linkedin.max_posts_per_run",
        "value": 50,
        "category": SettingCategory.LINKEDIN,
        "description": "Max posts to fetch per run",
        "default_value": 50,
        "validation_rules": {"type": "int", "min": 1, "max": 500},
    },
    {
        "key": "ai.provider",
        "value": "mistral",
        "category": SettingCategory.AI,
        "description": "AI provider",
        "default_value": "mistral",
        "validation_rules": {
            "type": "enum",
            "values": ["mistral"],
        },
    },
    {
        "key": "ai.temperature",
        "value": 0.2,
        "category": SettingCategory.AI,
        "description": "AI temperature",
        "default_value": 0.2,
        "validation_rules": {"type": "float", "min": 0.0, "max": 1.0},
    },
    {
        "key": "scheduler.system_health_check.cron",
        "value": "*/5 * * * *",
        "category": SettingCategory.SCHEDULER,
        "description": "Health check job cron",
        "default_value": "*/5 * * * *",
        "validation_rules": {"type": "regex", "pattern": r"^(.+ ){4}.+$"},
    },
    {
        "key": "scheduler.configuration_refresh.cron",
        "value": "*/10 * * * *",
        "category": SettingCategory.SCHEDULER,
        "description": "Config refresh job cron",
        "default_value": "*/10 * * * *",
        "validation_rules": {"type": "regex", "pattern": r"^(.+ ){4}.+$"},
    },
    {
        "key": "scheduler.linkedin_monitor.cron",
        "value": "0 * * * *",
        "category": SettingCategory.SCHEDULER,
        "description": "LinkedIn monitor job cron",
        "default_value": "0 * * * *",
        "validation_rules": {"type": "regex", "pattern": r"^(.+ ){4}.+$"},
    },
    {
        "key": "scheduler.cleanup_task.cron",
        "value": "0 0 * * *",
        "category": SettingCategory.SCHEDULER,
        "description": "Cleanup task job cron",
        "default_value": "0 0 * * *",
        "validation_rules": {"type": "regex", "pattern": r"^(.+ ){4}.+$"},
    },
    {
        "key": "scheduler.database_backup.cron",
        "value": "0 2 * * *",
        "category": SettingCategory.SCHEDULER,
        "description": "Database backup job cron",
        "default_value": "0 2 * * *",
        "validation_rules": {"type": "regex", "pattern": r"^(.+ ){4}.+$"},
    },
    {
        "key": "scheduler.job_timeout",
        "value": 300,
        "category": SettingCategory.SCHEDULER,
        "description": "Maximum job execution time (seconds)",
        "default_value": 300,
        "validation_rules": {"type": "int", "min": 10, "max": 3600},
    },
    {
        "key": "scheduler.circuit_breaker_threshold",
        "value": 3,
        "category": SettingCategory.SCHEDULER,
        "description": "Failures before disabling job",
        "default_value": 3,
        "validation_rules": {"type": "int", "min": 1, "max": 10},
    },
    {
        "key": "scheduler.retry_attempts",
        "value": 3,
        "category": SettingCategory.SCHEDULER,
        "description": "Retries per execution",
        "default_value": 3,
        "validation_rules": {"type": "int", "min": 0, "max": 5},
    },
    {
        "key": "linkedin.browser.headless",
        "value": "true",
        "category": SettingCategory.LINKEDIN,
        "description": "Run browser in headless mode",
        "default_value": "true",
        "validation_rules": {"type": "enum", "values": ["true", "false"]},
    },
    {
        "key": "linkedin.browser.user_agent",
        "value": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "category": SettingCategory.LINKEDIN,
        "description": "Browser User Agent",
        "default_value": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "validation_rules": {"type": "regex", "pattern": ".*"},
    },
    {
        "key": "linkedin.browser.viewport",
        "value": "1920x1080",
        "category": SettingCategory.LINKEDIN,
        "description": "Browser viewport size",
        "default_value": "1920x1080",
        "validation_rules": {"type": "regex", "pattern": r"^\d+x\d+$"},
    },
    {
        "key": "linkedin.browser.locale",
        "value": "en-US",
        "category": SettingCategory.LINKEDIN,
        "description": "Browser locale",
        "default_value": "en-US",
        "validation_rules": {"type": "regex", "pattern": ".*"},
    },
    {
        "key": "linkedin.browser.timezone",
        "value": "America/New_York",
        "category": SettingCategory.LINKEDIN,
        "description": "Browser timezone",
        "default_value": "America/New_York",
        "validation_rules": {"type": "regex", "pattern": ".*"},
    },
    {
        "key": "linkedin.browser.launch_arguments",
        "value": "",
        "category": SettingCategory.LINKEDIN,
        "description": "Browser launch arguments (comma separated)",
        "default_value": "",
        "validation_rules": {"type": "regex", "pattern": ".*"},
    },
    {
        "key": "linkedin.session.max_lifetime_hours",
        "value": 24,
        "category": SettingCategory.LINKEDIN,
        "description": "Maximum session lifetime in hours",
        "default_value": 24,
        "validation_rules": {"type": "int", "min": 1, "max": 720},
    },
    {
        "key": "linkedin.search.keywords",
        "value": "software engineering internship",
        "category": SettingCategory.LINKEDIN,
        "description": "Search keywords (comma separated)",
        "default_value": "software engineering internship",
        "validation_rules": {"type": "regex", "pattern": ".*"},
    },
    {
        "key": "linkedin.search.companies",
        "value": "google,microsoft,amazon",
        "category": SettingCategory.LINKEDIN,
        "description": "Target companies (comma separated)",
        "default_value": "",
        "validation_rules": {"type": "regex", "pattern": ".*"},
    },
    {
        "key": "linkedin.search.locations",
        "value": "United States",
        "category": SettingCategory.LINKEDIN,
        "description": "Target locations (comma separated)",
        "default_value": "United States",
        "validation_rules": {"type": "regex", "pattern": ".*"},
    },
    {
        "key": "linkedin.search.time_window_hours",
        "value": 24,
        "category": SettingCategory.LINKEDIN,
        "description": "Time window to search for in hours",
        "default_value": 24,
        "validation_rules": {"type": "int", "min": 1, "max": 720},
    },
    {
        "key": "linkedin.search.mode",
        "value": "Keyword",
        "category": SettingCategory.LINKEDIN,
        "description": "Search mode (Keyword / Company)",
        "default_value": "Keyword",
        "validation_rules": {"type": "enum", "options": ["Keyword", "Company"]},
    },
    {
        "key": "linkedin.search.delay_seconds",
        "value": 5,
        "category": SettingCategory.LINKEDIN,
        "description": "Delay between searches in seconds",
        "default_value": 5,
        "validation_rules": {"type": "int", "min": 1, "max": 60},
    },
    {
        "key": "parser.batch_size",
        "value": 50,
        "category": SettingCategory.APPLICATION,
        "description": "Number of posts to parse per batch",
        "default_value": 50,
        "validation_rules": {"type": "int", "min": 1, "max": 500},
    },
    {
        "key": "scheduler.parser_monitor.cron",
        "value": "*/10 * * * *",
        "category": SettingCategory.SCHEDULER,
        "description": "Cron schedule for parser monitor",
        "default_value": "*/10 * * * *",
        "validation_rules": {"type": "regex", "pattern": "^(@(annually|yearly|monthly|weekly|daily|hourly|reboot))|(@every (\\d+(ns|us|µs|ms|s|m|h))+)|((((\\d+,)+\\d+|(\\d+(\\/|-)\\d+)|\\d+|\\*) ?){5,7})$"},
    },
    {
        "key": "recruiter.batch_size",
        "value": 50,
        "category": SettingCategory.APPLICATION,
        "description": "Number of internships to process per batch for recruiters",
        "default_value": 50,
        "validation_rules": {"type": "int", "min": 1, "max": 500},
    },
    {
        "key": "scheduler.recruiter_extractor.cron",
        "value": "0 * * * *",
        "category": SettingCategory.SCHEDULER,
        "description": "Cron schedule for recruiter extractor",
        "default_value": "0 * * * *",
        "validation_rules": {"type": "regex", "pattern": "^(@(annually|yearly|monthly|weekly|daily|hourly|reboot))|(@every (\\d+(ns|us|µs|ms|s|m|h))+)|((((\\d+,)+\\d+|(\\d+(\\/|-)\\d+)|\\d+|\\*) ?){5,7})$"},
    },
    {
        "key": "scheduler.ai_enrichment.cron",
        "value": "0 * * * *",
        "category": SettingCategory.SCHEDULER,
        "description": "Cron schedule for AI enrichment",
        "default_value": "0 * * * *",
        "validation_rules": {"type": "regex", "pattern": "^(@(annually|yearly|monthly|weekly|daily|hourly|reboot))|(@every (\\d+(ns|us|µs|ms|s|m|h))+)|((((\\d+,)+\\d+|(\\d+(\\/|-)\\d+)|\\d+|\\*) ?){5,7})$"},
    },

    {
        "key": "ai.model",
        "value": "mistral-large",
        "category": SettingCategory.APPLICATION,
        "description": "AI Model",
        "default_value": "mistral-large",
        "validation_rules": {"type": "string"},
    },

    {
        "key": "ai.max_tokens",
        "value": 1024,
        "category": SettingCategory.APPLICATION,
        "description": "AI Max Tokens",
        "default_value": 1024,
        "validation_rules": {"type": "int"},
    },
    {
        "key": "ai.retry_count",
        "value": 3,
        "category": SettingCategory.APPLICATION,
        "description": "AI Retry Count",
        "default_value": 3,
        "validation_rules": {"type": "int", "min": 0, "max": 10},
    },
    {
        "key": "ai.batch_size",
        "value": 20,
        "category": SettingCategory.APPLICATION,
        "description": "AI Batch Size",
        "default_value": 20,
        "validation_rules": {"type": "int", "min": 1, "max": 100},
    },
    {
        "key": "scheduler.notification.cron",
        "value": "*/5 * * * *",
        "category": SettingCategory.SCHEDULER,
        "description": "Cron schedule for immediate notifications",
        "default_value": "*/5 * * * *",
        "validation_rules": {"type": "regex", "pattern": "^(@(annually|yearly|monthly|weekly|daily|hourly|reboot))|(@every (\\d+(ns|us|µs|ms|s|m|h))+)|((((\\d+,)+\\d+|(\\d+(\\/|-)\\d+)|\\d+|\\*) ?){5,7})$"},
    },
    {
        "key": "scheduler.daily_digest.cron",
        "value": "0 9 * * *",
        "category": SettingCategory.SCHEDULER,
        "description": "Cron schedule for daily digest",
        "default_value": "0 9 * * *",
        "validation_rules": {"type": "regex", "pattern": "^(@(annually|yearly|monthly|weekly|daily|hourly|reboot))|(@every (\\d+(ns|us|µs|ms|s|m|h))+)|((((\\d+,)+\\d+|(\\d+(\\/|-)\\d+)|\\d+|\\*) ?){5,7})$"},
    },
    {
        "key": "scheduler.weekly_digest.cron",
        "value": "0 9 * * 1",
        "category": SettingCategory.SCHEDULER,
        "description": "Cron schedule for weekly digest",
        "default_value": "0 9 * * 1",
        "validation_rules": {"type": "regex", "pattern": "^(@(annually|yearly|monthly|weekly|daily|hourly|reboot))|(@every (\\d+(ns|us|µs|ms|s|m|h))+)|((((\\d+,)+\\d+|(\\d+(\\/|-)\\d+)|\\d+|\\*) ?){5,7})$"},
    },
    {
        "key": "notification.enabled.immediate",
        "value": True,
        "category": SettingCategory.APPLICATION,
        "description": "Enable immediate notifications",
        "default_value": True,
        "validation_rules": {"type": "bool"},
    },
    {
        "key": "notification.opportunity_threshold",
        "value": 75,
        "category": SettingCategory.APPLICATION,
        "description": "Min opportunity score to trigger notification",
        "default_value": 75,
        "validation_rules": {"type": "int", "min": 0, "max": 100},
    },
    {
        "key": "notification.retry_count",
        "value": 3,
        "category": SettingCategory.APPLICATION,
        "description": "Notification Retry Count",
        "default_value": 3,
        "validation_rules": {"type": "int", "min": 0, "max": 10},
    },
    {
        "key": "notification.recipients",
        "value": "dhilipkumar.240086@cse.ritchennai.edu.in",
        "category": SettingCategory.APPLICATION,
        "description": "Notification Recipients",
        "default_value": "dhilipkumar.240086@cse.ritchennai.edu.in",
        "validation_rules": {"type": "string"},
    },
    {
        "key": "notification.smtp.host",
        "value": app_settings.smtp_host,
        "category": SettingCategory.APPLICATION,
        "description": "SMTP Host",
        "default_value": app_settings.smtp_host,
        "validation_rules": {"type": "string"},
    },
    {
        "key": "notification.smtp.port",
        "value": app_settings.smtp_port,
        "category": SettingCategory.APPLICATION,
        "description": "SMTP Port",
        "default_value": app_settings.smtp_port,
        "validation_rules": {"type": "int"},
    },
    {
        "key": "notification.smtp.username",
        "value": app_settings.smtp_username,
        "category": SettingCategory.APPLICATION,
        "description": "SMTP Username",
        "default_value": app_settings.smtp_username,
        "validation_rules": {"type": "string"},
    },
    {
        "key": "notification.smtp.password",
        "value": app_settings.smtp_password,
        "category": SettingCategory.APPLICATION,
        "description": "SMTP Password",
        "default_value": app_settings.smtp_password,
        "validation_rules": {"type": "string"},
    },
    {
        "key": "notification.smtp.tls",
        "value": str(app_settings.smtp_use_tls).lower(),
        "category": SettingCategory.APPLICATION,
        "description": "SMTP Use TLS (true/false)",
        "default_value": str(app_settings.smtp_use_tls).lower(),
        "validation_rules": {"type": "string"},
    },
    {
        "key": "app.log_level",
        "value": "INFO",
        "category": SettingCategory.APPLICATION,
        "description": "Logging level",
        "default_value": "INFO",
        "validation_rules": {
            "type": "enum",
            "values": ["DEBUG", "INFO", "WARN", "ERROR"],
        },
    },
]


class SystemSettingsService:
    @staticmethod
    def validate_value(value: Any, rules: Optional[dict]) -> None:
        if not rules:
            return

        expected_type = rules.get("type")
        if expected_type == "int":
            if not isinstance(value, int):
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_ENTITY, "Value must be an integer"
                )
            if "min" in rules and value < rules["min"]:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_ENTITY, f"Min value is {rules['min']}"
                )
            if "max" in rules and value > rules["max"]:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_ENTITY, f"Max value is {rules['max']}"
                )
        elif expected_type == "float":
            if not isinstance(value, (int, float)):
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_ENTITY, "Value must be a number"
                )
            if "min" in rules and value < rules["min"]:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_ENTITY, f"Min value is {rules['min']}"
                )
            if "max" in rules and value > rules["max"]:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_ENTITY, f"Max value is {rules['max']}"
                )
        elif expected_type == "enum":
            if value not in rules.get("values", []):
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_ENTITY,
                    f"Value must be one of {rules['values']}",
                )
        elif expected_type == "regex":
            if not isinstance(value, str) or not re.match(
                rules.get("pattern", ""), value
            ):
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_ENTITY, "Value does not match format"
                )

    @staticmethod
    async def get_all(
        db: AsyncSession, skip: int = 0, limit: int = 100
    ) -> List[SystemSetting]:
        return await settings_repo.get_multi(db, skip=skip, limit=limit)

    @staticmethod
    async def get_by_key(db: AsyncSession, key: str) -> SystemSetting:
        setting = await settings_repo.get_by_key(db, key)
        if not setting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Setting not found"
            )
        return setting

    @staticmethod
    async def update_by_key(
        db: AsyncSession, key: str, value_in: Any, current_user: Optional[User] = None
    ) -> SystemSetting:
        setting = await SystemSettingsService.get_by_key(db, key)

        SystemSettingsService.validate_value(value_in, setting.validation_rules)

        db_obj = await settings_repo.update(
            db, db_obj=setting, obj_in={"value": value_in}
        )
        if current_user:
            db_obj.updated_by = current_user.id
            db.add(db_obj)
            await db.commit()
            await db.refresh(db_obj)

        return db_obj

    @staticmethod
    async def reset_to_defaults(db: AsyncSession) -> List[SystemSetting]:
        for conf in DEFAULT_SETTINGS:
            existing = await settings_repo.get_by_key(db, conf["key"])
            if existing:
                await settings_repo.update(
                    db, db_obj=existing, obj_in={"value": conf["default_value"]}
                )
            else:
                db_obj = SystemSetting(**conf)
                db.add(db_obj)
        await db.commit()
        return await settings_repo.get_multi(db, skip=0, limit=100)


class ConfigurationCache:
    _instance = None

    def __init__(self):
        self._cache = {}

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = ConfigurationCache()
        return cls._instance

    async def reload(self, db):
        settings = await SystemSettingsService.get_all(db, limit=1000)
        if not settings:
            settings = await SystemSettingsService.reset_to_defaults(db)
        new_cache = {}
        for s in settings:
            new_cache[s.key] = s.value
        self._cache = new_cache

    def get(self, key: str, default=None):
        return self._cache.get(key, default)

    def get_all(self):
        return self._cache


config_cache = ConfigurationCache.get_instance()
