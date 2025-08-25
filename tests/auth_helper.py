#!/usr/bin/env python
"""Authentication helper for integration tests - saves cookies for reuse."""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from playwright.async_api import async_playwright


COOKIE_CACHE = Path("tests/fixtures/cookies.json")


async def interactive_auth():
    """Perform interactive authentication and save cookies."""
    kagi_token = os.environ.get("KAGI_TOKEN")
    if not kagi_token:
        print("Error: KAGI_TOKEN environment variable is required")
        print("Set it with: export KAGI_TOKEN='your_kagi_token'")
        sys.exit(1)
    
    print("Starting interactive authentication...")
    print("A browser window will open. Please sign in if needed.")
    print()
    
    async with async_playwright() as p:
        # Launch browser in non-headless mode for user interaction
        browser = await p.chromium.launch(headless=False)
        
        try:
            page = await browser.new_page()
            
            print(f"Navigating to Kagi with token...")
            await page.goto(f"https://kagi.com/search?token={kagi_token}")
            
            print("Waiting for authentication to complete...")
            # Wait for the user to complete authentication
            await page.wait_for_url("https://kagi.com/", timeout=60000)
            
            print("Authentication successful! Saving cookies...")
            
            # Get cookies
            cookies = await page.context.cookies()
            
            # Save cookies to cache
            COOKIE_CACHE.parent.mkdir(parents=True, exist_ok=True)
            with open(COOKIE_CACHE, 'w') as f:
                json.dump({
                    "cookies": cookies,
                    "saved_at": datetime.now().isoformat()
                }, f, indent=2)
            
            print(f"✅ Cookies saved to {COOKIE_CACHE}")
            print(f"   Total cookies: {len(cookies)}")
            print()
            print("These cookies will be used for integration tests.")
            print("They will remain valid for approximately 30 days.")
            
        finally:
            await browser.close()


async def verify_cached_cookies():
    """Verify that cached cookies exist and are valid."""
    if not COOKIE_CACHE.exists():
        print("❌ No cached cookies found")
        return False
    
    with open(COOKIE_CACHE) as f:
        data = json.load(f)
        cookies = data.get("cookies", [])
        saved_at = datetime.fromisoformat(data.get("saved_at"))
        
        age = datetime.now() - saved_at
        print(f"✅ Found cached cookies")
        print(f"   Saved: {saved_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Age: {age.days} days, {age.seconds // 3600} hours")
        print(f"   Total cookies: {len(cookies)}")
        
        if age.days >= 30:
            print("   ⚠️  Cookies may be expired (>30 days old)")
            return False
        
        return True


async def main():
    """Main function for the auth helper."""
    print("=" * 60)
    print("Kagi MCP Test Authentication Helper")
    print("=" * 60)
    print()
    
    # Check existing cookies
    if await verify_cached_cookies():
        print()
        response = input("Cookies exist. Re-authenticate? (y/N): ").strip().lower()
        if response != 'y':
            print("Using existing cookies.")
            return
    
    print()
    await interactive_auth()


if __name__ == "__main__":
    asyncio.run(main())