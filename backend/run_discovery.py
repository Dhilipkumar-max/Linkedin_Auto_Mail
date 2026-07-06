import asyncio
from app.services.linkedin.discovery import LinkedInDiscoveryEngine

async def run():
    engine = LinkedInDiscoveryEngine()
    print("Starting LinkedIn Discovery...")
    try:
        count = await engine.discover_new_posts()
        print(f"Discovery finished. Found {count} new posts.")
    except Exception as e:
        print("Discovery failed:", str(e))

if __name__ == "__main__":
    asyncio.run(run())
