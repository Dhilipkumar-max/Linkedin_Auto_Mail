import logging
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

try:
    engine = create_async_engine(
        settings.database_url,
        echo=(settings.environment == "development"),
        future=True
    )
    AsyncSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    Base = declarative_base()
except Exception as e:
    logger.critical("Failed to initialize database engine", extra={"error": str(e)})
    raise

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            logger.error("Database session error", extra={"error": str(e)})
            await session.rollback()
            raise
        finally:
            await session.close()
