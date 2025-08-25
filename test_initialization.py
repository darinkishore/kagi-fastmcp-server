#!/usr/bin/env python
"""Test initialization of the Kagi FastMCP server components."""

import asyncio
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))


async def test_initialization():
    """Test that all components can be imported and initialized."""
    
    print("Testing component imports...")
    
    # Test imports
    try:
        from models.types import SearchResult, SearchResponse
        print("✓ Models imported successfully")
    except Exception as e:
        print(f"✗ Failed to import models: {e}")
        return False
    
    try:
        from auth.providers import create_bearer_auth
        print("✓ Auth provider imported successfully")
    except Exception as e:
        print(f"✗ Failed to import auth: {e}")
        return False
    
    try:
        from services.browser import KagiBrowserService
        print("✓ Browser service imported successfully")
    except Exception as e:
        print(f"✗ Failed to import browser service: {e}")
        return False
    
    try:
        from server import mcp, initialize_server
        print("✓ Server imported successfully")
    except Exception as e:
        print(f"✗ Failed to import server: {e}")
        return False
    
    # Test data model creation
    try:
        result = SearchResult(
            title="Test Title",
            url="https://example.com",
            snippet="Test snippet"
        )
        response = SearchResponse(
            results=[result],
            query="test",
            total_found=1
        )
        print("✓ Data models work correctly")
    except Exception as e:
        print(f"✗ Failed to create data models: {e}")
        return False
    
    # Test auth creation
    try:
        auth = create_bearer_auth("test-token")
        print("✓ Auth provider created successfully")
    except Exception as e:
        print(f"✗ Failed to create auth: {e}")
        return False
    
    # Test browser service creation (without initialization)
    try:
        service = KagiBrowserService("test-token")
        print("✓ Browser service created successfully")
        print(f"  Cookie path: {service.cookie_path}")
    except Exception as e:
        print(f"✗ Failed to create browser service: {e}")
        return False
    
    print("\n✅ All component tests passed!")
    return True


if __name__ == "__main__":
    success = asyncio.run(test_initialization())
    sys.exit(0 if success else 1)