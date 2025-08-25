#!/usr/bin/env python
"""Test script for the Kagi FastMCP server."""

import asyncio
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from fastmcp import Client
from fastmcp.client.auth import BearerAuth


async def test_server():
    """Test the MCP server functionality."""
    print("Testing Kagi FastMCP Server...")
    
    # Get access token
    access_token = os.environ.get("ACCESS_TOKEN", "test-token")
    
    # Create client with authentication
    client = Client(
        "http://localhost:8000",
        auth=BearerAuth(token=access_token) if access_token else None
    )
    
    async with client:
        print("\n1. Testing server connection...")
        # List available tools
        tools = await client.list_tools()
        print(f"   Available tools: {[t.name for t in tools]}")
        
        print("\n2. Testing search tool...")
        # Test search
        result = await client.call_tool(
            "search",
            {"query": "python fastmcp"}
        )
        print(f"   Search returned {result.get('total_found', 0)} results")
        if result.get('results'):
            print(f"   First result: {result['results'][0]['title']}")
        
        print("\n3. Testing fetch_webpage tool...")
        # Test fetch
        content = await client.call_tool(
            "fetch_webpage",
            {"url": "https://example.com"}
        )
        print(f"   Fetched {len(content)} characters")
        
        print("\n✅ All tests passed!")


if __name__ == "__main__":
    # Check environment
    if not os.environ.get("KAGI_TOKEN"):
        print("Error: KAGI_TOKEN environment variable is required")
        sys.exit(1)
    
    print("Note: Make sure the server is running with:")
    print("  uv run python main.py")
    print()
    
    asyncio.run(test_server())