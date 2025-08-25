"""Pydantic models for Kagi MCP server."""

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    """Individual search result from Kagi."""
    
    title: str = Field(..., description="Title of search result")
    url: str = Field(..., description="URL of search result")
    snippet: str = Field(..., description="Search result snippet")


class SearchResponse(BaseModel):
    """Response containing search results."""
    
    results: list[SearchResult] = Field(..., description="List of search results")
    query: str = Field(..., description="The search query that was executed")
    total_found: int = Field(..., description="Total number of results found")