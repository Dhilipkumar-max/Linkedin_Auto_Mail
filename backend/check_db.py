import asyncio
from app.db.session import AsyncSessionLocal
from sqlalchemy import text

async def check():
    async with AsyncSessionLocal() as db:
        res = await db.execute(text("SELECT count(*) FROM raw_posts"))
        print('Total Raw Posts:', res.scalar())
        
        res = await db.execute(text("SELECT count(*) FROM internships"))
        print('Total Internships:', res.scalar())

        res = await db.execute(text("SELECT linkedin_post_url FROM raw_posts limit 5"))
        for r in res:
            print(r[0])

asyncio.run(check())
