import asyncio
import os
from playwright.async_api import async_playwright

STATE_FILE_PATH = "backend/data/sessions/state.json"

async def login():
    print("Starting browser for LinkedIn Login...")
    print("Please log in to LinkedIn in the browser window that opens.")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False) # Headful so user can interact
        context = await browser.new_context()
        page = await context.new_page()
        
        await page.goto("https://www.linkedin.com/login")
        print("\nWaiting for you to log in...")
        
        # Wait until the URL changes from login to feed, or wait for the feed container
        try:
            await page.wait_for_url("https://www.linkedin.com/feed/", timeout=300000) # 5 minutes timeout
            print("\nLogin successful! Saving session state...")
        except:
            print("\nTimeout waiting for login. If you logged in successfully, press Enter to save state anyway.")
            input()
            
        os.makedirs(os.path.dirname(STATE_FILE_PATH), exist_ok=True)
        await context.storage_state(path=STATE_FILE_PATH)
        print(f"Session saved successfully to {STATE_FILE_PATH}")
        print("You can now run the scraper!")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(login())
