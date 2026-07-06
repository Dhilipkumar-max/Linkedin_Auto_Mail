import asyncio
from app.db.session import AsyncSessionLocal
from sqlalchemy import select
from app.models.discovery import DiscoveryRun

async def check():
    async with AsyncSessionLocal() as db:
        runs = (await db.execute(select(DiscoveryRun))).scalars().all()
        for r in runs:
            print(f'{r.start_time} - {r.status} - {r.error_message}')

if __name__ == "__main__":
    asyncio.run(check())
