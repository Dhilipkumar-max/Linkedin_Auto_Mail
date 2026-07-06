import asyncio
from app.db.session import AsyncSessionLocal
from sqlalchemy import select
from app.models.entities import Internship

async def check():
    async with AsyncSessionLocal() as db:
        ints = (await db.execute(select(Internship))).scalars().all()
        print('Total Internships:', len(ints))
        for i in ints:
            print(f"- {i.title} | Status: {i.status} | AI: {i.ai_status} | Notif: {i.notification_status} | Score: {i.opportunity_score}")

if __name__ == "__main__":
    asyncio.run(check())
