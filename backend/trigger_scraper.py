import asyncio
import logging
from app.db.session import AsyncSessionLocal
from app.services.linkedin.discovery import OpportunityDiscoveryService
from app.services.linkedin.session import LinkedInSessionManager
from app.services.settings import config_cache

logging.basicConfig(level=logging.INFO)

async def trigger_real_scraper():
    print("Starting REAL LinkedIn Discovery (Triggered Manually)...")
    
    # Ensure config is loaded
    async with AsyncSessionLocal() as db:
        await config_cache.reload(db)
        
    session_manager = LinkedInSessionManager.get_instance()
    
    try:
        # Start browser session
        print("Starting browser session...")
        await session_manager.start_session()
        
        # Run discovery
        discovery_service = OpportunityDiscoveryService()
        print("Executing discovery workflow...")
        run_id = await discovery_service.run_discovery()
        
        # Await the background workflow to finish
        await discovery_service._execute_discovery_workflow(run_id)
        print(f"Scraping completed! Run ID: {run_id}")
        
    except Exception as e:
        print(f"Scraping Failed: {str(e)}")
    finally:
        print("Stopping browser session...")
        await session_manager.stop_session()

if __name__ == "__main__":
    asyncio.run(trigger_real_scraper())
