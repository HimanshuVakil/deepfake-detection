"""
Multi-platform scraper — now powered by Playwright.
Supports: Unsplash, Pexels, Pixabay (no authentication required).
"""

from app.services.playwright_scraper import PlaywrightScraper

# Singleton used by routes
scraper = PlaywrightScraper()
