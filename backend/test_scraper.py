import asyncio
import httpx
import urllib.parse
import os
from dotenv import load_dotenv

load_dotenv()

async def test_scraper():
    api_key = os.getenv("SCRAPER_API_KEY")
    query = 'site:linkedin.com/posts/ "software engineering internship"'
    encoded_query = urllib.parse.quote(query)
    google_url = f"https://www.google.com/search?q={encoded_query}"
    
    scraper_url = f"https://api.scraperapi.com?api_key={api_key}&url={urllib.parse.quote(google_url)}"
    print(f"Fetching from Google...")
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(scraper_url)
        print("Status Code:", response.status_code)
        
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(response.text, "html.parser")
        
        post_urls = []
        import re
        for a in soup.find_all('a', href=True):
            href = a['href']
            if "linkedin.com/posts/" in href:
                match = re.search(r'(https://\w*\.?linkedin\.com/posts/[^\&]+)', href)
                if match:
                    post_urls.append(match.group(1))
                    
        print(f"Found {len(post_urls)} candidate URLs.")
        if not post_urls:
            # Let's print all hrefs to see what we actually got
            print("HREFS:")
            for a in soup.find_all('a', href=True):
                print(a['href'])
        else:
            for url in post_urls:
                print("URL:", url)

if __name__ == "__main__":
    asyncio.run(test_scraper())
