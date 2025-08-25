# Kagi FastMCP Server

A modular FastMCP server for searching Kagi and fetching web pages with persistent cookie authentication.

## Features

- **Single Sign-On**: Authenticate once, cookies persist for ~30 days
- **Persistent Cookie Storage**: Cookies saved to `~/.kagi_mcp/cookies.json`
- **FastMCP Tools**:
  - `search`: Search Kagi.com
  - `fetch_webpage`: Fetch and convert web pages to markdown
- **Bearer Token Authentication**: Secure MCP client access
- **Progress Reporting**: Real-time updates via MCP Context

## Installation

```bash
# Install dependencies
uv sync

# Install Playwright browsers
uv run playwright install chromium
```

## Configuration

Set environment variables:

```bash
# Required
export KAGI_TOKEN="your_kagi_token"        # For Kagi authentication
export ACCESS_TOKEN="your_access_token"    # For MCP client auth

# Optional
export KAGIAPI_PORT=8000                   # Server port (default: 8000)
export LOGGING_LEVEL=INFO                  # Log level (default: INFO)
```

## Running the Server

### As HTTP Server (for testing)

```bash
uv run python main.py
```

The server will:
1. Check for existing cookies in `~/.kagi_mcp/cookies.json`
2. If valid cookies exist, skip authentication
3. If no cookies or expired, authenticate once with Kagi
4. Start HTTP server on port 8000

### As MCP Server (for Claude Desktop/Cursor)

```bash
uv run python main.py --stdio
```

## Testing

### Component Tests

```bash
# Test that all components work
uv run python test_initialization.py
```

### Integration Tests

```bash
# Run integration tests
uv run python tests/test_integration.py

# If cookies are needed, run the auth helper
uv run python tests/auth_helper.py
```

### Manual Testing

```bash
# Start the server
uv run python main.py

# In another terminal, run the test client
uv run python test_server.py
```

## Architecture

```
kagiapi/
├── services/
│   └── browser.py          # KagiBrowserService with cookie persistence
├── models/
│   └── types.py            # Pydantic models (SearchResult, SearchResponse)
├── auth/
│   └── providers.py        # Bearer token authentication
├── server.py               # FastMCP server with tools
├── main.py                 # Entry point
└── tests/
    ├── test_integration.py # Integration tests
    └── auth_helper.py      # Interactive auth for tests
```

## Cookie Persistence

The server uses persistent cookie storage to avoid re-authentication:

1. **First Run**: Authenticates with Kagi, saves cookies to `~/.kagi_mcp/cookies.json`
2. **Subsequent Runs**: Loads cookies from disk, validates, skips authentication
3. **Cookie Expiry**: Re-authenticates only when cookies expire (>30 days)

Cookie file location: `~/.kagi_mcp/cookies.json` (permissions: 600)

## MCP Client Usage

```python
from fastmcp import Client
from fastmcp.client.auth import BearerAuth

async def example():
    client = Client(
        "http://localhost:8000",
        auth=BearerAuth(token="your_access_token")
    )
    
    async with client:
        # Search Kagi
        result = await client.call_tool(
            "search",
            {"query": "python fastmcp"}
        )
        print(f"Found {result['total_found']} results")
        
        # Fetch webpage
        content = await client.call_tool(
            "fetch_webpage",
            {"url": "https://example.com"}
        )
        print(f"Fetched {len(content)} characters")
```

## Differences from Original FastAPI Implementation

| Feature | Original (FastAPI) | New (FastMCP) |
|---------|-------------------|---------------|
| Framework | FastAPI + custom MCP | Pure FastMCP |
| Authentication | In-memory cookies | Persistent cookies |
| Re-auth frequency | Every server start | Every ~30 days |
| Architecture | Monolithic | Modular services |
| Testing | Basic | Comprehensive with mocks |
| MCP Features | Basic | Full Context support |

## Troubleshooting

### No KAGI_TOKEN

```
Error: KAGI_TOKEN environment variable is required
```

Solution: Set your Kagi token:
```bash
export KAGI_TOKEN="your_kagi_token"
```

### Authentication Failed

```
ValueError: Invalid token or authentication failed
```

Solution: Check your KAGI_TOKEN is valid and active.

### Cookies Expired

If you see authentication happening on every start:
1. Delete old cookies: `rm ~/.kagi_mcp/cookies.json`
2. Restart the server to re-authenticate

## Development

### Running Tests

```bash
# Lint code
uv run ruff check --fix .

# Format code
uv run ruff format .

# Run tests
uv run python tests/test_integration.py
```

### Adding New Tools

Add new tools to `server.py`:

```python
@mcp.tool
async def my_tool(
    param: str,
    ctx: Context
) -> dict:
    """Tool description."""
    await ctx.info(f"Processing: {param}")
    # Implementation
    return {"result": "data"}
```

## License

Apache 2.0