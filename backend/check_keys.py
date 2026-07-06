import asyncio
from app.db.session import AsyncSessionLocal
from sqlalchemy import text

async def check():
    async with AsyncSessionLocal() as db:
        res = await db.execute(text("SELECT value FROM system_settings WHERE key='linkedin.search.keywords'"))
        val = res.scalar()
        print('Keywords in DB:', val)
        if not val:
            # Let's insert it so it works
            print("Inserting default keywords...")
            await db.execute(text("INSERT INTO system_settings (key, value, category) VALUES ('linkedin.search.keywords', 'Software Engineer Intern, AI Intern', 'LINKEDIN')"))
            await db.commit()

asyncio.run(check())
