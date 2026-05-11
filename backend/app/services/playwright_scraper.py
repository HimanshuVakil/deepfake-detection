"""
Playwright-based media scraper for image and video platforms.
No authentication needed — all public content.
"""

import asyncio
import concurrent.futures
import os
import logging
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
import requests
from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)

DOWNLOAD_FOLDER = "uploads/social_media"

# Search URL templates per platform
PLATFORM_URLS = {
    'unsplash':     'https://unsplash.com/s/photos/{query}',
    'pexels':       'https://www.pexels.com/search/{query}/',
    'pixabay':      'https://pixabay.com/images/search/{query}/',
    'dailymotion':  'https://www.dailymotion.com/search/{query}/videos',
    'rumble':       'https://rumble.com/search/video?q={query}',
}

# Patterns to skip (icons, logos, UI chrome)
_SKIP_PATTERNS = [
    'avatar', 'icon', 'logo', 'favicon', 'badge', 'button', 'emoji',
    'pixel', 'tracker', '16x', '32x', '48x', '64x', '1x1', 'ads',
    'profile_pic', 'static.', 'placeholder', 'blank', 'spinner'
]


def _is_ui_asset(url: str) -> bool:
    """Return True if the URL looks like a UI icon / logo, not real media."""
    url_lower = url.lower()
    return any(p in url_lower for p in _SKIP_PATTERNS)


async def scrape_media(target_url: str, platform: str = '') -> List[str]:
    """
    Launch a headless Chromium browser, navigate to target_url,
    wait for video/img elements to load, and return unique media URLs.
    For video platforms (dailymotion, rumble) intercepts network requests
    to capture actual video CDN files; falls back to thumbnails.
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        )
        page = await context.new_page()

        links: List[str] = []

        # ── Video platforms: intercept CDN responses for actual .mp4 files ──
        if platform in ('dailymotion', 'rumble'):
            intercepted: List[str] = []

            def on_response(response):
                url = response.url
                if any(ext in url.lower() for ext in ('.mp4', '.webm', '.m3u8')):
                    if not _is_ui_asset(url) and url not in intercepted:
                        intercepted.append(url)

            page.on("response", on_response)

            logger.info(f"Scraping (video interception): {target_url}")
            try:
                await page.goto(target_url, wait_until="networkidle", timeout=35000)
            except Exception:
                try:
                    await page.goto(target_url, timeout=35000)
                except Exception:
                    pass

            # Scroll to trigger lazy-load of video thumbnails / players
            for i in range(3):
                await page.evaluate(
                    f"window.scrollTo(0, document.body.scrollHeight * {(i+1)/3})"
                )
                await page.wait_for_timeout(1500)

            # Use intercepted video files if found
            if intercepted:
                links = intercepted
            else:
                # Fallback: grab thumbnail images from the search results
                # These are still face images useful for detection
                if platform == 'dailymotion':
                    # Dailymotion thumbnails live at s1/s2.dmcdn.net
                    thumb_els = await page.query_selector_all("img[src*='dmcdn'], img[data-src*='dmcdn']")
                    for el in thumb_els:
                        for attr in ("src", "data-src"):
                            src = await el.get_attribute(attr)
                            if src and src.startswith("http"):
                                links.append(src)
                                break
                elif platform == 'rumble':
                    # Rumble thumbnails are in <img> inside video listing cards
                    thumb_els = await page.query_selector_all(
                        "img[src*='sp.rmbl'], img[src*='rumble.com'], .videostream__image img, .video-item img"
                    )
                    for el in thumb_els:
                        src = await el.get_attribute("src")
                        if src and src.startswith("http") and not _is_ui_asset(src):
                            links.append(src)

                # Generic fallback: any img element
                if not links:
                    img_els = await page.query_selector_all("img")
                    for el in img_els:
                        for attr in ("src", "data-src"):
                            src = await el.get_attribute(attr)
                            if src and src.startswith("http") and not _is_ui_asset(src):
                                links.append(src)
                                break

        # ── Image platforms: standard DOM scraping ──
        else:
            logger.info(f"Scraping: {target_url}")
            try:
                await page.goto(target_url, wait_until="networkidle", timeout=30000)
            except Exception:
                await page.goto(target_url, timeout=30000)

            try:
                await page.wait_for_selector("video, img, source", timeout=8000)
            except Exception:
                logger.warning(f"No media selectors found within timeout on {target_url}")

            await page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
            await page.wait_for_timeout(1500)

            media_elements = await page.query_selector_all("video, img, source")
            for el in media_elements:
                for attr in ("src", "data-src", "data-lazy", "srcset"):
                    src = await el.get_attribute(attr)
                    if src:
                        src = src.split(",")[0].split(" ")[0].strip()
                    if src and src.startswith("http") and not _is_ui_asset(src):
                        links.append(src)
                        break

        await browser.close()

        unique = list(dict.fromkeys(links))
        logger.info(f"Found {len(unique)} unique media URLs on {target_url}")
        return unique


def download_file(url: str, folder: str = DOWNLOAD_FOLDER) -> Optional[str]:
    """
    Stream-download a media file from url into folder.
    Returns the local filepath, or None on failure.
    """
    os.makedirs(folder, exist_ok=True)

    raw_name = url.split("/")[-1].split("?")[0]
    filename = raw_name if raw_name else f"media_{datetime.now().timestamp()}"
    if not os.path.splitext(filename)[1]:
        url_path = url.split("?")[0].lower()
        if any(x in url_path for x in ('.mp4', '.webm', '.mov')):
            filename += ".mp4"
        else:
            filename += ".jpg"

    local_path = os.path.join(folder, filename)

    # Skip if already downloaded
    if os.path.exists(local_path) and os.path.getsize(local_path) > 0:
        logger.info(f"Already exists, skipping: {local_path}")
        return local_path

    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        with requests.get(url, stream=True, timeout=30, headers=headers) as r:
            r.raise_for_status()
            with open(local_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
        logger.info(f"Downloaded: {local_path}")
        return local_path
    except Exception as e:
        logger.error(f"Download failed ({url}): {e}")
        return None


def _detect_media_type(filepath: str) -> str:
    ext = os.path.splitext(filepath)[1].lower()
    if ext in (".mp4", ".mov", ".avi", ".mkv", ".webm"):
        return "video"
    if ext in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"):
        return "image"
    if ext in (".mp3", ".wav", ".ogg", ".flac", ".aac", ".m4a"):
        return "audio"
    return "image"  # default to image instead of "unknown"


class PlaywrightScraper:
    """
    Unified Playwright scraper for image, video, and audio platforms.
    """

    supported_platforms = [
        "unsplash", "pexels", "pixabay",
        "dailymotion", "rumble",
    ]

    def __init__(self, download_path: str = DOWNLOAD_FOLDER):
        self.download_path = download_path
        Path(download_path).mkdir(parents=True, exist_ok=True)

    def initialize_all(self) -> Dict[str, bool]:
        return {p: True for p in self.supported_platforms}

    def search(self, platform: str, query: str,
               search_type: str = "keyword", limit: int = 20) -> List[Dict]:
        platform = platform.lower().strip()
        if platform not in self.supported_platforms:
            logger.error(f"Unsupported platform: {platform}")
            return []

        url_template = PLATFORM_URLS[platform]
        target_url = url_template.format(query=query.replace(" ", "+"))

        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(asyncio.run, scrape_media(target_url, platform))
                media_urls = future.result(timeout=60)
        except Exception as e:
            logger.error(f"Playwright scrape failed for {platform}: {e}")
            return []

        results = []
        for idx, url in enumerate(media_urls[:limit]):
            url_path = url.split("?")[0]
            media_type = _detect_media_type(url_path)
            results.append({
                "platform":   platform,
                "media_id":   f"{platform}_{query}_{idx}",
                "author":     platform.replace("_", " ").title(),
                "title":      f"{query} — {platform.replace('_', ' ').title()} #{idx + 1}",
                "caption":    query,
                "created_at": datetime.utcnow(),
                "url":        url,
                "media_type": media_type,
            })

        logger.info(f"{platform}: found {len(results)} media items for '{query}'")
        return results

    def download_media(self, platform: str, media_info: Dict) -> Optional[str]:
        url = media_info.get("url")
        if not url:
            return None
        return download_file(url, folder=self.download_path)

    def batch_search_and_download(self, platform: str, search_query: str,
                                  search_type: str = "keyword",
                                  limit: int = 20) -> List[Dict]:
        search_results = self.search(platform, search_query, search_type, limit)
        processed = []

        for media_info in search_results:
            filepath = self.download_media(platform, media_info)
            media_info["filepath"] = filepath
            processed.append(media_info)

        logger.info(
            f"batch_search_and_download({platform}, '{search_query}'): "
            f"{len(processed)} items processed"
        )
        return processed

    def get_platform_info(self, platform: str) -> Dict:
        info = {
            "unsplash": {
                "name": "Unsplash",
                "description": "High-resolution public photos",
                "media_types": ["image"],
                "authentication": "None",
                "reliability": "✓ Excellent",
            },
            "pexels": {
                "name": "Pexels Photos",
                "description": "Free stock photos",
                "media_types": ["image"],
                "authentication": "None",
                "reliability": "✓ Excellent",
            },
            "pixabay": {
                "name": "Pixabay Photos",
                "description": "Free photos and illustrations",
                "media_types": ["image"],
                "authentication": "None",
                "reliability": "✓ Excellent",
            },
            "pexels_videos": {
                "name": "Pexels Videos",
                "description": "Free stock videos",
                "media_types": ["video"],
                "authentication": "None",
                "reliability": "✓ Excellent",
            },
            "pixabay_videos": {
                "name": "Pixabay Videos",
                "description": "Free videos",
                "media_types": ["video"],
                "authentication": "None",
                "reliability": "✓ Excellent",
            },
            "dailymotion": {
                "name": "Dailymotion",
                "description": "User-uploaded videos — real-world deepfake candidates",
                "media_types": ["video"],
                "authentication": "None",
                "reliability": "✓ Good",
            },
            "rumble": {
                "name": "Rumble",
                "description": "Open video platform with user-uploaded content",
                "media_types": ["video"],
                "authentication": "None",
                "reliability": "✓ Good",
            },
        }
        return info.get(platform.lower().strip(), {})
