from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, ValidationError

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="InternWatch AI", description="Name of the application")
    app_version: str = Field(default="1.0.0", description="Version of the application")
    environment: str = Field(default="development", description="Deployment environment")
    frontend_url: str = Field(default="http://localhost:5173", description="Frontend URL")
    api_prefix: str = Field(default="/api/v1", description="API Prefix")
    cors_origins: str = Field(default="*", description="Comma-separated list of CORS origins")

    database_url: str = Field(..., description="SQLite connection string")

    ai_provider: str = Field(default="mistral", description="AI provider to use")
    ai_model: str = Field(default="mistral-large", description="AI model to use")
    mistral_api_key: str = Field(..., description="Mistral API Key")
    mistral_base_url: str = Field(default="https://api.mistral.ai/v1", description="Mistral Base URL")

    linkedin_email: str = Field(..., description="LinkedIn Account Email")
    linkedin_password: str = Field(..., description="LinkedIn Account Password")

    scheduler_enabled: bool = Field(default=True, description="Enable or disable scheduler")
    cron_interval: str = Field(..., description="Scheduler interval")
    max_posts_per_run: int = Field(default=50, description="Max posts per run")
    scheduler_timeout: int = Field(default=3600, description="Scheduler Timeout in seconds")
    scheduler_retries: int = Field(default=3, description="Scheduler max retries")

    parser_batch_size: int = Field(default=50, description="Parser batch size")
    parser_timeout: int = Field(default=300, description="Parser timeout")

    notification_batch_size: int = Field(default=20, description="Notification batch size")
    notification_threshold: int = Field(default=80, description="Notification score threshold")
    notification_admin_email: str = Field(..., description="Notification admin email")

    smtp_enabled: bool = Field(default=True, description="SMTP Enabled")
    smtp_host: str = Field(default="smtp.gmail.com", description="SMTP Host")
    smtp_port: int = Field(default=587, description="SMTP Port")
    smtp_username: str = Field(..., description="SMTP Username")
    smtp_password: str = Field(..., description="SMTP Password")
    smtp_from: str = Field(..., description="SMTP From Address")
    smtp_use_tls: bool = Field(default=True, description="SMTP Use TLS")

    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

@lru_cache()
def get_settings() -> Settings:
    try:
        return Settings()  # type: ignore
    except ValidationError as e:
        missing_vars = [str(err['loc'][0]) for err in e.errors() if err['type'] == 'missing']
        if missing_vars:
            error_msg = f"Startup failed! Missing required environment variables: {', '.join(missing_vars)}"
            raise Exception(error_msg)
        raise
