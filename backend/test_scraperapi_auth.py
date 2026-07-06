import httpx
import asyncio

async def test():
    print("--- Testing httpbin.org ---")
    payload1 = { 'api_key': '66d6e185a341f3cbe3d2a6b1a77d403b', 'url': 'https://httpbin.org/' }
    async with httpx.AsyncClient(timeout=30) as client:
        r1 = await client.get('https://api.scraperapi.com/', params=payload1)
        print(f"Status: {r1.status_code}")

    print("\n--- Testing linkedin.com ---")
    payload2 = { 'api_key': '66d6e185a341f3cbe3d2a6b1a77d403b', 'url': 'https://www.linkedin.com/', 'premium': 'true' }
    async with httpx.AsyncClient(timeout=30) as client:
        r2 = await client.get('https://api.scraperapi.com/', params=payload2)
        print(f"Status: {r2.status_code}")
        if r2.status_code != 200:
            print(f"Error Message: {r2.text}")

asyncio.run(test())
