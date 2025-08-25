"""FastMCP server for Kagi search and web fetching."""

import logging
import os
from typing import Annotated

from fastmcp import FastMCP, Context
from pydantic import Field

from models.types import SearchResponse, SearchResult
from services.browser import KagiBrowserService
from auth.providers import create_bearer_auth

logger = logging.getLogger(__name__)

# Global service instance (initialized at startup)
browser_service: KagiBrowserService = None

# Create FastMCP server instance
mcp = FastMCP(
    name="KagiSearch",
    instructions="Search Kagi.com and fetch web pages using browser automation with persistent authentication"
)


@mcp.tool
async def search(
    query: Annotated[str, Field(description="The search query to execute on Kagi")],
    ctx: Context
) -> SearchResponse:
    """
    Search Kagi.com for information.
    
    This tool performs a web search using Kagi's search engine and returns
    structured results including titles, URLs, and snippets.
    """
    await ctx.info(f"Searching Kagi for: {query}")
    
    try:
        # Report initial progress
        await ctx.report_progress(progress=25, total=100)
        
        # Perform the search
        results = await browser_service.search(query)
        
        # Report completion
        await ctx.report_progress(progress=100, total=100)
        
        await ctx.debug(f"Found {len(results)} results for query: {query}")
        
        return SearchResponse(
            results=results,
            query=query,
            total_found=len(results)
        )
    except Exception as e:
        await ctx.error(f"Search failed: {str(e)}")
        raise


@mcp.tool
async def fetch_webpage(
    url: Annotated[str, Field(description="The URL of the webpage to fetch")],
    ctx: Context
) -> str:
    """
    Fetch and convert a webpage to markdown format.
    
    This tool fetches the content of a webpage and converts it to clean markdown,
    removing scripts, styles, and other non-content elements.
    """
    await ctx.info(f"Fetching webpage: {url}")
    
    try:
        # Report initial progress
        await ctx.report_progress(progress=50, total=100)
        
        # Fetch the page
        content = await browser_service.fetch_page(url)
        
        # Report completion
        await ctx.report_progress(progress=100, total=100)
        
        await ctx.debug(f"Successfully fetched {len(content)} characters from {url}")
        
        return content
    except Exception as e:
        await ctx.error(f"Failed to fetch {url}: {str(e)}")
        raise


async def initialize_server():
    """Initialize the browser service with persistent cookies."""
    global browser_service
    
    # Get Kagi token from environment
    kagi_token = os.environ.get("KAGI_TOKEN")
    if not kagi_token:
        raise ValueError("KAGI_TOKEN environment variable is required")
    
    # Initialize browser service
    browser_service = KagiBrowserService(kagi_token)
    await browser_service.initialize()
    
    logger.info("KagiBrowserService initialized successfully")
    
    # Setup authentication if ACCESS_TOKEN is provided
    access_token = os.environ.get("ACCESS_TOKEN")
    if access_token:
        mcp.auth = create_bearer_auth(access_token)
        logger.info("Bearer authentication configured")
    else:
        logger.warning("No ACCESS_TOKEN provided - server running without authentication")