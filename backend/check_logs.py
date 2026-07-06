import asyncio
from app.db.session import AsyncSessionLocal
from sqlalchemy import text

async def check():
    async with AsyncSessionLocal() as db:
        res = await db.execute(text("SELECT message, error_trace FROM system_logs WHERE module_name='Discovery' ORDER BY created_at DESC LIMIT 10"))
        for r in res:
            print(r[0], r[1])

asyncio.run(check())
