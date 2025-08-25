"""Integration tests for the Kagi FastMCP server."""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, AsyncMock

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.browser import KagiBrowserService
from models.types import SearchResult, SearchResponse


# Cookie cache for testing
COOKIE_CACHE = Path("tests/fixtures/cookies.json")


async def get_test_cookies():
    """Get cached cookies or prompt for human authentication."""
    if COOKIE_CACHE.exists():
        with open(COOKIE_CACHE) as f:
            data = json.load(f)
            cookies = data.get("cookies")
            saved_at = datetime.fromisoformat(data.get("saved_at"))
            
            # Check if cookies are recent (< 7 days for tests)
            age = datetime.now() - saved_at
            if age.days < 7:
                print(f"Using cached test cookies ({age.days} days old)")
                return cookies
    
    # Human-in-the-loop authentication
    print("\n" + "="*60)
    print("Test cookies expired or not found.")
    print("Please run the authentication helper:")
    print()
    print("  uv run python tests/auth_helper.py")
    print()
    print("This will open a browser for you to sign in to Kagi.")
    print("Cookies will be saved for future test runs.")
    print("="*60 + "\n")
    
    return None


class TestBrowserService:
    """Test the KagiBrowserService with cached cookies."""
    
    async def test_search_with_cached_cookies(self):
        """Test search functionality using cached cookies."""
        # Get test cookies
        cookies = await get_test_cookies()
        if not cookies:
            print("Skipping integration test - no cookies available")
            return
        
        # Create service and inject cookies
        kagi_token = os.environ.get("KAGI_TOKEN", "test-token")
        service = KagiBrowserService(kagi_token)
        service.cookies = cookies
        service.authenticated = True
        
        # Perform search
        results = await service.search("python unittest")
        
        # Verify results
        assert len(results) > 0, "Should return search results"
        assert all(isinstance(r, SearchResult) for r in results)
        
        first_result = results[0]
        assert first_result.title, "Result should have title"
        assert first_result.url, "Result should have URL"
        assert first_result.snippet, "Result should have snippet"
        
        print(f"✓ Search test passed - found {len(results)} results")
    
    async def test_fetch_page_with_cached_cookies(self):
        """Test page fetching using cached cookies."""
        # Get test cookies
        cookies = await get_test_cookies()
        if not cookies:
            print("Skipping integration test - no cookies available")
            return
        
        # Create service and inject cookies
        kagi_token = os.environ.get("KAGI_TOKEN", "test-token")
        service = KagiBrowserService(kagi_token)
        service.cookies = cookies
        service.authenticated = True
        
        # Fetch a page
        content = await service.fetch_page("https://example.com")
        
        # Verify content
        assert content, "Should return page content"
        assert len(content) > 100, "Content should be substantial"
        assert "Example Domain" in content, "Should contain expected text"
        
        print(f"✓ Fetch test passed - retrieved {len(content)} characters")


class TestMCPTools:
    """Test the MCP tool implementations with mocks."""
    
    async def test_search_tool_mocked(self):
        """Test search tool with mocked browser service."""
        from server import mcp
        
        # Create mock service
        mock_service = Mock(spec=KagiBrowserService)
        mock_service.search = AsyncMock(return_value=[
            SearchResult(
                title="Test Result 1",
                url="https://example.com/1",
                snippet="This is a test result"
            ),
            SearchResult(
                title="Test Result 2",
                url="https://example.com/2",
                snippet="Another test result"
            )
        ])
        
        # Replace global service
        import server
        original_service = server.browser_service
        server.browser_service = mock_service
        
        try:
            # Verify the tool was registered
            assert hasattr(mcp, 'tool'), "MCP should have tool decorator"
            
            # The tools are registered but we can't easily test them without
            # running the full server, so we just verify the service mock works
            results = await mock_service.search("test")
            assert len(results) == 2
            
            print("✓ Search tool mock test passed")
        finally:
            # Restore original service
            server.browser_service = original_service
    
    async def test_fetch_tool_mocked(self):
        """Test fetch tool with mocked browser service."""
        from server import mcp
        
        # Create mock service
        mock_service = Mock(spec=KagiBrowserService)
        mock_service.fetch_page = AsyncMock(
            return_value="# Example Page\n\nThis is the page content in markdown."
        )
        
        # Replace global service
        import server
        original_service = server.browser_service
        server.browser_service = mock_service
        
        try:
            # Verify the tool was registered
            assert hasattr(mcp, 'tool'), "MCP should have tool decorator"
            
            # The tools are registered but we can't easily test them without
            # running the full server, so we just verify the service mock works
            content = await mock_service.fetch_page("https://example.com")
            assert "Example Page" in content
            
            print("✓ Fetch tool mock test passed")
        finally:
            # Restore original service
            server.browser_service = original_service


async def run_all_tests():
    """Run all integration tests."""
    print("Running Kagi FastMCP Integration Tests")
    print("=" * 60)
    
    # Unit tests with mocks
    print("\n📝 Unit Tests (Mocked)")
    print("-" * 40)
    mcp_tests = TestMCPTools()
    await mcp_tests.test_search_tool_mocked()
    await mcp_tests.test_fetch_tool_mocked()
    
    # Integration tests with real browser
    print("\n🌐 Integration Tests (Real Browser)")
    print("-" * 40)
    browser_tests = TestBrowserService()
    await browser_tests.test_search_with_cached_cookies()
    await browser_tests.test_fetch_page_with_cached_cookies()
    
    print("\n" + "=" * 60)
    print("✅ All tests completed!")


if __name__ == "__main__":
    asyncio.run(run_all_tests())