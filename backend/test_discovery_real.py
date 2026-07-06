import asyncio
from app.services.linkedin.discovery import OpportunityDiscoveryService
from app.db.session import AsyncSessionLocal
from app.services.settings import config_cache
import logging

logging.basicConfig(level=logging.INFO)

async def run_discovery():
    print("Starting REAL LinkedIn Discovery...")
    async with AsyncSessionLocal() as db:
        await config_cache.reload(db)
        
    engine = OpportunityDiscoveryService()
    try:
        result = await engine.run_discovery()
        print(f"Discovery Run ID: {result}")
        await engine._execute_discovery_workflow(result)
        print("Discovery finished!")
    except Exception as e:
        print(f"Discovery Failed: {str(e)}")
        
if __name__ == "__main__":
    asyncio.run(run_discovery())
