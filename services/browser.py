"""Browser service for Kagi authentication and searches with persistent cookie storage."""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from playwright.async_api import ElementHandle, Page, async_playwright

from models.types import SearchResult

logger = logging.getLogger(__name__)


class KagiBrowserService:
    """Manages browser automation for Kagi with persistent cookie storage."""
    
    def __init__(self, kagi_token: str, cookie_path: Path = None):
        """
        Initialize the browser service.
        
        Args:
            kagi_token: The Kagi authentication token
            cookie_path: Path to store cookies (defaults to ~/.kagi_mcp/cookies.json)
        """
        self.kagi_token = kagi_token
        self.cookie_path = cookie_path or Path.home() / ".kagi_mcp" / "cookies.json"
        self.cookies = None
        self.authenticated = False
        
    async def initialize(self):
        """Load existing cookies or authenticate if needed."""
        logger.info("Initializing KagiBrowserService...")
        
        # Try to load existing cookies first
        if await self.load_cookies():
            logger.info("Found existing cookies, validating...")
            if await self.validate_cookies():
                self.authenticated = True
                logger.info("Cookies are valid, skipping authentication")
                return  # Skip authentication, cookies still valid!
            else:
                logger.info("Cookies invalid or expired, re-authenticating...")
        else:
            logger.info("No existing cookies found, authenticating...")
        
        # Only authenticate if no valid cookies
        await self.authenticate()
        await self.save_cookies()
        logger.info("Authentication complete and cookies saved")
        
    async def load_cookies(self) -> bool:
        """Load cookies from disk if they exist and are recent."""
        if not self.cookie_path.exists():
            logger.debug(f"Cookie file {self.cookie_path} does not exist")
            return False
            
        try:
            with open(self.cookie_path, 'r') as f:
                data = json.load(f)
                self.cookies = data.get("cookies")
                
                # Check if cookies are recent (< 30 days old)
                saved_at_str = data.get("saved_at")
                if saved_at_str:
                    saved_at = datetime.fromisoformat(saved_at_str)
                    age = datetime.now() - saved_at
                    if age < timedelta(days=30):
                        logger.debug(f"Cookies are {age.days} days old, still valid")
                        return True
                    else:
                        logger.debug(f"Cookies are {age.days} days old, expired")
                        return False
        except Exception as e:
            logger.error(f"Failed to load cookies: {e}")
            return False
            
        return False
    
    async def save_cookies(self):
        """Persist cookies to disk."""
        self.cookie_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.cookie_path, 'w') as f:
            json.dump({
                "cookies": self.cookies,
                "saved_at": datetime.now().isoformat()
            }, f, indent=2)
        
        # Set secure permissions (read/write for user only)
        self.cookie_path.chmod(0o600)
        logger.debug(f"Cookies saved to {self.cookie_path}")
    
    async def validate_cookies(self) -> bool:
        """Quick check if cookies still work by trying to access Kagi."""
        if not self.cookies:
            return False
            
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                try:
                    page = await browser.new_page()
                    await page.context.add_cookies(self.cookies)
                    
                    # Try to access Kagi search page
                    await page.goto("https://kagi.com/search", timeout=10000)
                    
                    # Check if we're still logged in by looking for search box
                    search_box = await page.query_selector('input[type="search"]')
                    if search_box:
                        logger.debug("Cookie validation successful")
                        return True
                    else:
                        logger.debug("Cookie validation failed - search box not found")
                        return False
                finally:
                    await browser.close()
        except Exception as e:
            logger.error(f"Cookie validation failed: {e}")
            return False
    
    async def authenticate(self):
        """Authenticate with Kagi token and get cookies."""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                page = await browser.new_page()
                
                # Authenticate using token
                await page.goto(f"https://kagi.com/search?token={self.kagi_token}")
                
                # Verify authentication succeeded
                result = urlparse(page.url)
                if result.path != "/":
                    raise ValueError("Invalid token or authentication failed")
                
                # Store cookies
                self.cookies = await page.context.cookies()
                self.authenticated = True
                logger.info("Authentication successful")
            finally:
                await browser.close()
    
    async def search(self, query: str) -> list[SearchResult]:
        """
        Search Kagi using stored cookies.
        
        Args:
            query: The search query
            
        Returns:
            List of search results
        """
        if not self.authenticated:
            await self.initialize()
            
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                page = await browser.new_page()
                
                # Add stored cookies
                await page.context.add_cookies(self.cookies)
                
                # Perform search
                results = await self._perform_search(page, query)
                if results:
                    return [SearchResult(**r) for r in results]
                return []
            finally:
                await browser.close()
    
    async def fetch_page(self, url: str) -> str:
        """
        Fetch and convert a webpage to markdown using stored cookies.
        
        Args:
            url: The URL to fetch
            
        Returns:
            Page content as markdown
        """
        if not self.authenticated:
            await self.initialize()
            
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                page = await browser.new_page()
                
                # Add stored cookies
                await page.context.add_cookies(self.cookies)
                
                # Fetch page
                try:
                    await page.goto(url, timeout=5000)
                    content = await page.content()
                except Exception as e:
                    logger.error(f"Failed to fetch content from {url}: {e}")
                    return f"Failed to fetch {url}: {str(e)}"
                
                # Convert to markdown
                from markdownify import markdownify as md
                return md(content, strip=["script", "style", "header", "footer"])
            finally:
                await browser.close()
    
    async def _perform_search(self, page: Page, query: str) -> Optional[list[dict]]:
        """Internal method to perform search with retry logic."""
        await page.goto(f"https://kagi.com/search?q={query}")
        
        for attempt in range(5):
            result = await page.query_selector(".results-box")
            if not result:
                logger.debug(f"Search results not found for query: {query}, retrying...")
                await asyncio.sleep(0.5)
                continue
                
            search_results = await result.query_selector_all(".search-result")
            if len(search_results) == 0:
                logger.debug(f"No search results for query: {query}, retrying...")
                await asyncio.sleep(0.5)
                continue
                
            return await self._parse_search_results(search_results)
        
        logger.warning(f"Failed to get search results for query: {query}")
        return []
    
    async def _parse_search_results(self, search_results: list[ElementHandle]) -> list[dict]:
        """Parse search results from page elements."""
        results = []
        for result in search_results:
            try:
                # Get title
                title_elem = await result.query_selector(".__sri-title")
                if not title_elem:
                    logger.debug("Search result title not found, skipping...")
                    continue
                title = await title_elem.inner_text()
                
                # Get URL
                url_box = await result.query_selector(".__sri-url-box")
                if not url_box:
                    logger.debug("Search result URL box not found, skipping...")
                    continue
                url_link = await url_box.query_selector("a")
                if not url_link:
                    logger.debug("Search result URL link not found, skipping...")
                    continue
                url = await url_link.get_attribute("href")
                if not url:
                    logger.debug("Search result URL attribute not found, skipping...")
                    continue
                
                # Get snippet
                snippet_elem = await result.query_selector(".__sri-desc")
                if not snippet_elem:
                    logger.debug("Search result snippet not found, skipping...")
                    continue
                snippet = await snippet_elem.inner_text()
                
                results.append({
                    "title": title,
                    "url": url,
                    "snippet": snippet
                })
            except Exception as e:
                logger.error(f"Error parsing search result: {e}")
                continue
        
        return results