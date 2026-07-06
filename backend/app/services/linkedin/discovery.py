import asyncio
import logging
import urllib.parse
import os
import uuid
import re
from datetime import datetime
from typing import Tuple, List
from dotenv import load_dotenv

load_dotenv()
import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.models.discovery import DiscoveryRun
from app.models.entities import ProcessingStatus, RawPost
from app.services.settings import config_cache

# Pipeline Services
from app.services.parser.pipeline import ParserPipelineService
from app.services.recruiter.pipeline import RecruiterPipelineService
from app.services.ai.pipeline import AIEnrichmentService
from app.services.notifications.pipeline import NotificationPipelineService

logger = logging.getLogger(__name__)

class OpportunityDiscoveryService:
    def __init__(self):
        self.scraper_api_key = os.getenv("SCRAPER_API_KEY", "")
        self.scraper_base_url = os.getenv("SCRAPER_BASE_URL", "https://api.scraperapi.com")
        if not self.scraper_api_key:
            logger.warning("SCRAPER_API_KEY is not set in environment variables.")

    async def get_metrics(self) -> dict:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(DiscoveryRun).order_by(DiscoveryRun.start_time.desc()).limit(1)
            )
            last_run = result.scalars().first()
            if not last_run:
                return {
                    "status": "HEALTHY",
                    "last_run_status": None,
                    "last_run_time": None,
                }

            return {
                "status": "HEALTHY" if last_run.status == "COMPLETED" else "DEGRADED",
                "last_run_status": last_run.status,
                "last_run_time": last_run.start_time,
            }

    async def run_discovery(self) -> str:
        # Create a new run record
        run_id = None
        async with AsyncSessionLocal() as db:
            run = DiscoveryRun(
                search_mode=config_cache.get("linkedin.search.mode", "Keyword")
            )
            db.add(run)
            await db.commit()
            await db.refresh(run)
            run_id = str(run.id)

        # Dispatch background task
        asyncio.create_task(self._execute_discovery_workflow(run_id))
        return run_id

    async def _execute_discovery_workflow(self, run_id: str):
        logger.info(f"Starting discovery workflow for run {run_id}")

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(DiscoveryRun).where(DiscoveryRun.id == uuid.UUID(run_id))
            )
            run = result.scalars().first()
            if not run:
                return

            try:
                # Get Configs
                keywords_str = config_cache.get("linkedin.search.keywords", "")
                max_posts = int(config_cache.get("linkedin.max_posts_per_run", 50))
                delay_sec = int(config_cache.get("linkedin.search.delay_seconds", 5))

                keywords = [k.strip() for k in keywords_str.split(",") if k.strip()]

                if not keywords:
                    raise ValueError("No keywords configured for search.")

                posts_collected = 0

                # Search Loop
                async with httpx.AsyncClient(timeout=60.0) as client:
                    for keyword in keywords:
                        if posts_collected >= max_posts:
                            break
                        posts, dups = await self._search_and_extract(
                            client,
                            db,
                            run,
                            keyword,
                            delay_sec,
                            max_posts - posts_collected,
                        )
                        posts_collected += posts
                        run.searches_executed += 1
                        run.duplicates_skipped += dups
                        run.posts_discovered += posts
                        await db.commit()

                # Success
                run.status = "COMPLETED"
                run.end_time = datetime.utcnow()
                await db.commit()
                logger.info(
                    f"Discovery run {run_id} completed successfully. Discovered {posts_collected} posts."
                )

                # TRIGGER DOWNSTREAM PIPELINE AUTOMATICALLY
                logger.info(f"Triggering downstream pipeline for run {run_id}...")
                await self._trigger_pipeline()
                logger.info(f"Downstream pipeline finished for run {run_id}.")

            except Exception as e:
                logger.error(f"Discovery run {run_id} failed: {e}")
                run.status = "FAILED"
                run.error_message = str(e)
                run.end_time = datetime.utcnow()
                await db.commit()

    async def _search_and_extract(
        self,
        client: httpx.AsyncClient,
        db: AsyncSession,
        run: DiscoveryRun,
        query: str,
        delay: int,
        limit: int,
    ) -> Tuple[int, int]:
        logger.info(f"Executing search via ScraperAPI: query='{query}'")

        # Use Google Search via ScraperAPI to find LinkedIn posts
        # e.g., site:linkedin.com/posts/ "Software Engineer Intern"
        clean_query = query.strip('"').strip("'")
        search_query = f'site:linkedin.com/posts/ "{clean_query}"'
        encoded_query = urllib.parse.quote(search_query)
        google_url = f"https://www.google.com/search?q={encoded_query}"
        
        scraper_url = f"{self.scraper_base_url}?api_key={self.scraper_api_key}&premium=true&url={urllib.parse.quote(google_url)}"
        
        try:
            response = await client.get(scraper_url)
            response.raise_for_status()
            await asyncio.sleep(delay)
        except Exception as e:
            logger.error(f"Failed to fetch search results from ScraperAPI: {e}")
            return 0, 0

        soup = BeautifulSoup(response.text, "html.parser")
        
        # Extract post URLs from Google search results
        # Google search result links are usually in <a> tags with href containing linkedin.com/posts/
        post_urls = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            if "linkedin.com/posts/" in href:
                # Clean Google URL tracking (e.g. /url?q=https://...)
                match = re.search(r'(https://\w*\.?linkedin\.com/posts/[^\&]+)', href)
                if match:
                    # sometimes the match has URL encoded characters we want to decode
                    clean_url = urllib.parse.unquote(match.group(1))
                    post_urls.append(clean_url)

        # Deduplicate the URLs found in this search
        post_urls = list(set(post_urls))
        logger.info(f"Found {len(post_urls)} candidate URLs from Google Search.")

        discovered = 0
        duplicates = 0

        for post_url in post_urls:
            if discovered >= limit:
                break

            try:
                # Deduplicate against database
                exists_query = await db.execute(
                    select(RawPost).where(RawPost.linkedin_post_url == post_url)
                )
                if exists_query.scalars().first():
                    duplicates += 1
                    continue

                # Fetch individual post via ScraperAPI
                post_scraper_url = f"{self.scraper_base_url}?api_key={self.scraper_api_key}&premium=true&url={urllib.parse.quote(post_url)}"
                post_resp = await client.get(post_scraper_url)
                post_resp.raise_for_status()
                await asyncio.sleep(delay)
                
                post_html = post_resp.text
                post_soup = BeautifulSoup(post_html, "html.parser")
                
                # Extract post text (often in article or main container, fallback to body text)
                raw_text = post_soup.get_text(separator=' ', strip=True)
                
                # Try to extract author, company, etc from meta tags or structured data
                author_name = "Unknown"
                author_profile_url = ""
                company_name = None
                posted_time = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

                # LinkedIn often puts author in title "Post by [Author]" or similar
                title_tag = post_soup.find("title")
                if title_tag and title_tag.text:
                    title_text = title_tag.text
                    if " | LinkedIn" in title_text:
                        author_name = title_text.replace(" | LinkedIn", "").strip()

                # Basic meta tag extraction
                for meta in post_soup.find_all("meta"):
                    if meta.get("property") == "og:title" and author_name == "Unknown":
                        author_name = meta.get("content", "Unknown")

                # Store it
                post = RawPost(
                    source_platform="LinkedIn",
                    linkedin_post_url=post_url,
                    post_author_name=author_name,
                    author_profile_url=author_profile_url,
                    company_name=company_name,
                    raw_text=raw_text,
                    raw_html=post_html,
                    posted_time_text=posted_time,
                    search_keyword=query,
                    discovery_method="Keyword",
                    processing_status=ProcessingStatus.PENDING,
                )
                db.add(post)
                discovered += 1

            except Exception as e:
                logger.warning(f"Error parsing candidate post {post_url}: {e}")

        await db.commit()
        return discovered, duplicates

    async def _trigger_pipeline(self):
        # 1. Parser
        logger.info("Running ParserPipelineService...")
        parser = ParserPipelineService()
        await parser.process_batch()
        
        # 2. Recruiter Extractor
        logger.info("Running RecruiterPipelineService...")
        recruiter = RecruiterPipelineService()
        await recruiter.process_batch()
        
        # 3. AI Enrichment
        logger.info("Running AIEnrichmentService...")
        ai_enrich = AIEnrichmentService()
        await ai_enrich.process_batch()
        
        # 4. Notification
        logger.info("Running NotificationPipelineService...")
        notification = NotificationPipelineService()
        await notification.process_batch()

