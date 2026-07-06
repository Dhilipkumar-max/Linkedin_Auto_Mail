import asyncio
from app.db.session import AsyncSessionLocal
from sqlalchemy import select
from app.models.scheduler import JobHistory

async def check():
    async with AsyncSessionLocal() as db:
        jobs = (await db.execute(
            select(JobHistory)
            .where(JobHistory.job_name == 'linkedin_monitor_job')
            .order_by(JobHistory.start_time.desc())
        )).scalars().all()
        for j in jobs:
            print(f'{j.start_time} - {j.status} - {j.error_message}')

if __name__ == "__main__":
    asyncio.run(check())
