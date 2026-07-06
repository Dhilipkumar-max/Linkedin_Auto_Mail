import asyncio
from app.db.session import engine
from app.models.base import Base
# Ensure all models are imported
import app.models

async def create_tables():
    print("Creating missing tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Done")

if __name__ == "__main__":
    asyncio.run(create_tables())
