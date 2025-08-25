#!/usr/bin/env python
"""Test the live FastMCP server."""

import asyncio
import json
from fastmcp import Client
from fastmcp.client.auth import BearerAuth


async def test_live_server():
    """Test the running FastMCP server."""
    print("Testing live Kagi FastMCP Server...")
    
    # Connect to the server (note the correct URL format)
    client = Client(
        "http://localhost:8000/mcp",  # This is the correct FastMCP URL
        auth=BearerAuth(token="test-token-12345")
    )
    
    try:
        async with client:
            print("✓ Connected to server")
            
            # List available tools
            tools = await client.list_tools()
            print(f"✓ Available tools: {[t.name for t in tools]}")
            
            # Test search
            print("\n🔍 Testing search...")
            search_result = await client.call_tool("search", {"query": "python programming"})
            
            # Use structured content which is already parsed
            result_data = search_result.structured_content
            
            print(f"✓ Search completed successfully")
            print(f"  Query: {result_data.get('query', 'unknown')}")
            print(f"  Total found: {result_data.get('total_found', 0)}")
            
            if result_data.get('results'):
                first = result_data['results'][0]
                print(f"  First result: {first.get('title', 'No title')}")
                print(f"  URL: {first.get('url', 'No URL')}")
            
            # Test fetch
            print("\n📄 Testing fetch_webpage...")
            fetch_result = await client.call_tool("fetch_webpage", {"url": "https://httpbin.org/html"})
            
            # Get content from the response
            if hasattr(fetch_result, 'structured_content') and fetch_result.structured_content:
                content = fetch_result.structured_content
            elif hasattr(fetch_result, 'content') and fetch_result.content:
                content = fetch_result.content[0].text if isinstance(fetch_result.content, list) else fetch_result.content
            else:
                content = str(fetch_result)
                
            print(f"✓ Fetched {len(content)} characters")
            if len(content) > 100:
                print(f"  Preview: {content[:100]}...")
            else:
                print(f"  Content: {content}")
            
            print("\n🎉 All tests passed!")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
        
    return True


if __name__ == "__main__":
    success = asyncio.run(test_live_server())
    if success:
        print("\n✅ Server is working correctly!")
    else:
        print("\n❌ Server tests failed!")