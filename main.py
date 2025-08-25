#!/usr/bin/env python
"""Main entry point for the Kagi FastMCP server."""

import asyncio
import logging
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from server import mcp, initialize_server


def setup_logging():
    """Configure logging based on environment variable."""
    log_level = os.environ.get("LOGGING_LEVEL", "INFO").upper()
    
    level_map = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }
    
    logging.basicConfig(
        level=level_map.get(log_level, logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    
    return logging.getLogger(__name__)


async def main():
    """Main entry point for the server."""
    logger = setup_logging()
    
    try:
        # Initialize the browser service
        logger.info("Starting Kagi FastMCP server...")
        await initialize_server()
        
        # Get port from environment or use default
        port = int(os.environ.get("KAGIAPI_PORT", "8000"))
        
        # Run the MCP server
        logger.info(f"Server ready on http://localhost:{port}")
        logger.info("Available tools: search, fetch_webpage")
        
        # Run using stdio transport (for MCP clients)
        if "--stdio" in sys.argv:
            logger.info("Running in stdio mode for MCP clients")
            from fastmcp.server.low_level import run_mcp_server
            async with mcp.server as server:
                await run_mcp_server(
                    server,
                    transport="stdio"
                )
        else:
            # Run as HTTP server
            logger.info(f"Running HTTP server on port {port}")
            import anyio
            try:
                await mcp.run(
                    transport="sse",
                    port=port,
                    host="0.0.0.0"
                )
            except RuntimeError as e:
                if "Already running" in str(e):
                    # Use uvicorn directly instead
                    logger.info("Using uvicorn server directly")
                    import uvicorn
                    from fastmcp.server.http import create_http_app
                    
                    app = create_http_app(mcp)
                    config = uvicorn.Config(
                        app=app,
                        host="0.0.0.0",
                        port=port,
                        log_level="info"
                    )
                    server = uvicorn.Server(config)
                    await server.serve()
                else:
                    raise
            
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    # Check required environment variables
    if not os.environ.get("KAGI_TOKEN"):
        print("Error: KAGI_TOKEN environment variable is required")
        print("Export it with: export KAGI_TOKEN='your_kagi_token'")
        sys.exit(1)
    
    if not os.environ.get("ACCESS_TOKEN"):
        print("Warning: ACCESS_TOKEN not set - server will run without authentication")
        print("For production, set: export ACCESS_TOKEN='your_access_token'")
    
    # Run the async main function
    asyncio.run(main())