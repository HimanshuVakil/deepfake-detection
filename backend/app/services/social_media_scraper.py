"""Social media content scraper service using Playwright for dynamic content"""

import os
import logging
import asyncio
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
import requests
from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)

class SocialMediaScraper:
    """
    Scrapes content from social media platforms using Playwright
    for dynamic content and reliable media extraction
    """

    def __init__(self, download_path: str = "uploads/social_media"):
        """
        Initialize scraper

        Args:
            download_path: Directory to save downloaded media
        """
        self.download_path = download_path
        self._ensure_download_dir()

    def _ensure_download_dir(self):
        """Ensure download directory exists"""
        Path(self.download_path).mkdir(parents=True, exist_ok=True)

    async def scrape_media(self, target_url: str) -> List[str]:
        """
        Scrape media URLs from a target URL using Playwright

        Args:
            target_url: URL to scrape

        Returns:
            List of unique media URLs
        """
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                )
                page = await context.new_page()

                logger.info(f"Scraping media from: {target_url}")
                await page.goto(target_url, wait_until="networkidle")

                # Wait for media elements to load
                try:
                    await page.wait_for_selector("video, img, source", timeout=5000)
                except:
                    logger.warning(f"No media elements found within timeout for {target_url}")

                # Extract media URLs from video, img, and source tags
                media_elements = await page.query_selector_all("video, img, source")
                links = []

                for el in media_elements:
                    # Handle different tag types
                    if await el.evaluate("el => el.tagName") == "VIDEO":
                        # Get src from video tag
                        src = await el.get_attribute("src")
                        if src and src.startswith("http"):
                            links.append(src)
                        # Also check source children
                        sources = await el.query_selector_all("source")
                        for source in sources:
                            src = await source.get_attribute("src")
                            if src and src.startswith("http"):
                                links.append(src)

                    elif await el.evaluate("el => el.tagName") == "SOURCE":
                        src = await el.get_attribute("src")
                        if src and src.startswith("http"):
                            links.append(src)

                    elif await el.evaluate("el => el.tagName") == "IMG":
                        src = await el.get_attribute("src")
                        if src and (src.startswith("http") or src.startswith("data:")):
                            links.append(src)

                await browser.close()

                # Return unique links
                unique_links = list(set(links))
                logger.info(f"Found {len(unique_links)} unique media items")
                return unique_links

        except Exception as e:
            logger.error(f"Error scraping media: {str(e)}")
            return []

    def download_file(self, url: str, folder: Optional[str] = None) -> Optional[str]:
        """
        Download media file from URL

        Args:
            url: Direct URL to media
            folder: Folder to save to (uses default if not specified)

        Returns:
            Local filepath or None if failed
        """
        if folder is None:
            folder = self.download_path

        try:
            if url.startswith("data:"):
                logger.warning("Skipping data URL (base64 encoded)")
                return None

            local_filename = os.path.join(folder, url.split("/")[-1].split("?")[0] or f"media_{datetime.now().timestamp()}")

            # Add file extension if missing
            if not os.path.splitext(local_filename)[1]:
                local_filename += ".media"

            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()

            with open(local_filename, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

            logger.info(f"Downloaded media to: {local_filename}")
            return local_filename

        except Exception as e:
            logger.error(f"Error downloading file from {url}: {str(e)}")
            return None

    def batch_search_and_download(self, platform: str, search_query: str,
                                  search_type: str = 'keyword',
                                  limit: int = 20) -> List[Dict]:
        """
        Search and download media in batch

        Args:
            platform: Social media platform
            search_query: Query to search for
            search_type: Type of search (not used in Playwright approach)
            limit: Number of items to retrieve

        Returns:
            List of downloaded media info
        """
        downloaded_media = []

        try:
            # Build search URL based on platform
            if platform.lower() == 'instagram':
                target_url = f"https://www.instagram.com/explore/tags/{search_query}/"
            elif platform.lower() == 'facebook':
                target_url = f"https://www.facebook.com/search/posts/?q={search_query}"
            elif platform.lower() == 'tiktok':
                target_url = f"https://www.tiktok.com/search/video?q={search_query}"
            else:
                logger.warning(f"Platform {platform} not directly supported")
                return []

            # Run async scraper
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            media_urls = loop.run_until_complete(self.scrape_media(target_url))
            loop.close()

            # Download media files
            for idx, url in enumerate(media_urls[:limit]):
                filepath = self.download_file(url)

                if filepath:
                    downloaded_media.append({
                        'media_id': f"{platform}_{search_query}_{idx}",
                        'platform': platform,
                        'media_type': self._detect_media_type(filepath),
                        'filepath': filepath,
                        'caption': search_query,
                        'author': 'unknown',
                        'url': url,
                        'posted_at': datetime.utcnow().isoformat()
                    })

            logger.info(f"Downloaded {len(downloaded_media)} media items from {platform}")
            return downloaded_media

        except Exception as e:
            logger.error(f"Error in batch download for {platform}: {str(e)}")
            return []

    def _detect_media_type(self, filepath: str) -> str:
        """
        Detect media type based on file extension

        Args:
            filepath: Path to file

        Returns:
            'image', 'video', or 'unknown'
        """
        ext = os.path.splitext(filepath)[1].lower()
        if ext in ['.mp4', '.mov', '.avi', '.mkv', '.webm']:
            return 'video'
        elif ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']:
            return 'image'
        else:
            return 'unknown'

    def get_download_path(self) -> str:
        """Get the download directory path"""
        return self.download_path


# Singleton instance
_scraper_instance = None

def get_scraper(download_path: str = "uploads/social_media") -> SocialMediaScraper:
    """Get or create scraper instance"""
    global _scraper_instance
    if _scraper_instance is None:
        _scraper_instance = SocialMediaScraper(download_path)
    return _scraper_instance
