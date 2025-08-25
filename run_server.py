#!/usr/bin/env python
"""Simple server runner for testing the FastMCP server."""

import asyncio
import logging
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from server import mcp, initialize_server


def setup_logging():
    """Configure logging."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    return logging.getLogger(__name__)


async def initialize():
    """Initialize the server."""
    logger = setup_logging()
    logger.info("Initializing Kagi FastMCP server...")
    
    await initialize_server()
    logger.info("Server initialized successfully")


def main():
    """Run the server."""
    # Initialize async components first
    asyncio.run(initialize())
    
    # Get port
    port = int(os.environ.get("KAGIAPI_PORT", "8000"))
    
    # Run the MCP server with HTTP transport
    print(f"Starting FastMCP server on http://localhost:{port}")
    print("Server will be accessible at http://localhost:{port}/mcp/")
    
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=port
    )


if __name__ == "__main__":
    # Check required environment variables
    if not os.environ.get("KAGI_TOKEN"):
        print("Error: KAGI_TOKEN environment variable is required")
        sys.exit(1)
    
    main()