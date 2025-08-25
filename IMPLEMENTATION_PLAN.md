# Kagi FastMCP Server Implementation Plan

## Executive Summary
Complete rewrite of the Kagi API server using pure FastMCP with modular architecture, shared browser service, and proper lifecycle management. This plan ensures **single sign-in** at startup with cookie reuse for all subsequent requests.

## Key Requirements & Constraints
- ✅ **Single Sign-In**: Authenticate ONCE at startup, reuse cookies for all requests
- ✅ **No Docker deployment** (use FastMCP CLI or Python entry point)
- ✅ **No backward compatibility needed** (complete replacement)
- ✅ **Integration testing with human-in-the-loop acceptable**
- ✅ **Environment-based configuration only where necessary**

## Architecture Overview

### Core Components

#### 1. KagiBrowserService (services/browser.py)
Shared browser automation service with **persistent cookie storage**.

```python
import json
from pathlib import Path
from datetime import datetime, timedelta

class KagiBrowserService:
    def __init__(self, kagi_token: str, cookie_path: Path = None):
        self.kagi_token = kagi_token
        self.cookie_path = cookie_path or Path.home() / ".kagi_mcp" / "cookies.json"
        self.cookies = None
        self.authenticated = False
        
    async def initialize(self):
        """Load existing cookies or authenticate if needed"""
        # Try to load existing cookies first
        if await self.load_cookies():
            if await self.validate_cookies():
                self.authenticated = True
                return  # Skip authentication, cookies still valid!
        
        # Only authenticate if no valid cookies
        await self.authenticate()
        await self.save_cookies()
        
    async def load_cookies(self) -> bool:
        """Load cookies from disk if they exist"""
        if self.cookie_path.exists():
            with open(self.cookie_path) as f:
                data = json.load(f)
                self.cookies = data.get("cookies")
                # Check if cookies are recent (e.g., < 30 days old)
                saved_at = datetime.fromisoformat(data.get("saved_at"))
                if datetime.now() - saved_at < timedelta(days=30):
                    return True
        return False
    
    async def save_cookies(self):
        """Persist cookies to disk"""
        self.cookie_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.cookie_path, 'w') as f:
            json.dump({
                "cookies": self.cookies,
                "saved_at": datetime.now().isoformat()
            }, f)
    
    async def validate_cookies(self) -> bool:
        """Quick check if cookies still work"""
        # Try a simple request to verify cookies are valid
        # Return True if working, False if need re-auth
        
    async def authenticate(self):
        """Authenticate with Kagi token and get cookies"""
        # Only called when no valid cookies exist
        # Your existing authentication logic
        
    async def search(self, query: str) -> list[SearchResult]:
        """Search using stored cookies"""
        # Create new browser instance
        # Add stored cookies
        # Perform search
        
    async def fetch_page(self, url: str) -> str:
        """Fetch page using stored cookies"""
        # Create new browser instance  
        # Add stored cookies
        # Fetch and convert to markdown
```

**Critical Pattern**: 
- **First run**: Authenticate once, save cookies to `~/.kagi_mcp/cookies.json`
- **Subsequent runs**: Load cookies from disk, validate they still work, skip authentication entirely
- **Cookie expiry**: Re-authenticate only when cookies expire (rare)

#### 2. FastMCP Server (server.py)
Pure FastMCP server with clean tool definitions.

```python
from fastmcp import FastMCP, Context
from services.browser import KagiBrowserService

mcp = FastMCP(
    name="KagiSearch",
    instructions="Search Kagi.com and fetch web pages using browser automation"
)

# Global service instance (initialized at startup)
browser_service: KagiBrowserService = None

@mcp.tool
async def search(query: str, ctx: Context) -> SearchResponse:
    """Search Kagi.com"""
    await ctx.info(f"Searching for: {query}")
    results = await browser_service.search(query)
    return SearchResponse(results=results, query=query, total_found=len(results))

@mcp.tool
async def fetch_webpage(url: str, ctx: Context) -> str:
    """Fetch webpage content as markdown"""
    await ctx.progress(0.5, f"Fetching {url}")
    content = await browser_service.fetch_page(url)
    await ctx.progress(1.0, "Complete")
    return content
```

#### 3. Data Models (models/types.py)
```python
from pydantic import BaseModel, Field

class SearchResult(BaseModel):
    title: str = Field(..., description="Title of search result")
    url: str = Field(..., description="URL of search result")
    snippet: str = Field(..., description="Search result snippet")

class SearchResponse(BaseModel):
    results: list[SearchResult]
    query: str
    total_found: int
```

#### 4. Authentication (auth/providers.py)
Simple bearer token validation for MCP clients.

```python
from fastmcp.server.auth.providers.bearer import BearerAuthProvider

class KagiAuthProvider(BearerAuthProvider):
    def __init__(self, valid_token: str):
        self.valid_token = valid_token
    
    async def validate_token(self, token: str) -> bool:
        return token == self.valid_token
```

## File Structure
```
kagiapi/
├── services/
│   ├── __init__.py
│   └── browser.py          # KagiBrowserService
├── models/
│   ├── __init__.py
│   └── types.py            # Pydantic models
├── auth/
│   ├── __init__.py
│   └── providers.py        # Bearer token auth
├── tests/
│   ├── __init__.py
│   ├── test_browser.py     # Browser service tests
│   ├── test_integration.py # Integration tests
│   └── fixtures/
│       └── cookies.json    # Saved cookies for testing
├── server.py               # Main FastMCP server
├── main.py                 # Entry point
└── IMPLEMENTATION_PLAN.md  # This document
```

## Integration Testing Strategy

### 1. Cookie Persistence for Testing
```python
# tests/test_integration.py
import json
from pathlib import Path

COOKIE_CACHE = Path("tests/fixtures/cookies.json")

async def get_test_cookies():
    """Get cached cookies or prompt for human authentication"""
    if COOKIE_CACHE.exists():
        with open(COOKIE_CACHE) as f:
            cookies = json.load(f)
            # Validate cookies haven't expired
            if cookies_valid(cookies):
                return cookies
    
    # Human-in-the-loop authentication
    print("Test cookies expired. Please authenticate:")
    print("1. Run: uv run python tests/auth_helper.py")
    print("2. Follow browser prompts to sign in")
    print("3. Cookies will be saved for future tests")
    
    # auth_helper.py will save cookies to COOKIE_CACHE
    return await interactive_auth()
```

### 2. Test Modes
```python
# Three testing approaches:

# 1. Unit tests with mocked browser service
async def test_search_tool_mocked():
    mock_service = Mock(spec=KagiBrowserService)
    mock_service.search.return_value = [
        SearchResult(title="Test", url="http://test.com", snippet="Test snippet")
    ]
    # Test MCP tool with mocked service

# 2. Integration tests with real browser (cached cookies)
async def test_search_integration():
    service = KagiBrowserService(os.getenv("KAGI_TOKEN"))
    service.cookies = await get_test_cookies()  # Reuse cached
    results = await service.search("test query")
    assert len(results) > 0

# 3. End-to-end MCP client tests
async def test_mcp_client_e2e():
    from fastmcp import Client
    async with Client("http://localhost:8000") as client:
        result = await client.call_tool("search", {"query": "test"})
        assert result["total_found"] > 0
```

### 3. Test Fixtures
- `cookies.json`: Cached authentication cookies (gitignored)
- `mock_responses.json`: Sample search results for unit tests
- `test_pages/`: Sample HTML pages for fetch testing

## Implementation Steps

### Phase 1: Core Structure
1. Create directory structure
2. Set up models/types.py with Pydantic models
3. Create auth/providers.py with bearer token auth

### Phase 2: Browser Service
1. Implement KagiBrowserService with single authentication
2. Port existing browser automation logic
3. Ensure cookie persistence and reuse
4. Add retry logic and error handling

### Phase 3: FastMCP Server
1. Create server.py with FastMCP instance
2. Implement search and fetch_webpage tools
3. Add Context-based logging and progress
4. Wire up authentication provider

### Phase 4: Testing
1. Create test structure
2. Implement cookie caching for tests
3. Write unit tests with mocks
4. Write integration tests
5. Create auth_helper.py for human-in-the-loop

### Phase 5: Entry Point
1. Create main.py with startup lifecycle
2. Add CLI argument parsing
3. Environment variable configuration
4. Run command: `uv run python main.py`

## Key Considerations

### Authentication Flow (CRITICAL)
1. **First Ever Run**: Authenticate with KAGI_TOKEN, save cookies to `~/.kagi_mcp/cookies.json`
2. **All Future Runs**: Load cookies from disk, validate, skip authentication
3. **Per Request**: Create fresh browser, ADD stored cookies, perform operation
4. **Re-auth Only When**: Cookies expire (30+ days) or validation fails
5. **Cookie Storage**: Persistent on disk at `~/.kagi_mcp/cookies.json`

### Browser Lifecycle
- Fresh browser instance per request (isolation)
- Shared cookies across all instances (no re-auth)
- Proper cleanup after each operation
- Headless mode by default

### Error Handling
- Retry logic for transient failures (existing 5 retries)
- Graceful degradation if selectors change
- Clear error messages via MCP Context
- Internal logging for debugging

### Security
- ACCESS_TOKEN for MCP client authentication
- KAGI_TOKEN for Kagi service authentication
- No token logging in production
- Secure cookie handling

## Environment Variables
```bash
# Required
KAGI_TOKEN=<your_kagi_token>        # For Kagi authentication
ACCESS_TOKEN=<random_token>         # For MCP client auth

# Optional
KAGIAPI_PORT=8000                   # Server port
LOGGING_LEVEL=INFO                  # Log level
BROWSER_HEADLESS=true               # Browser mode
```

## FastMCP Documentation References

Essential documentation for implementation:

1. **Core Concepts**
   - Quickstart: https://gofastmcp.com/getting-started/quickstart.md
   - Server Creation: https://gofastmcp.com/servers/server.md
   - Tools: https://gofastmcp.com/servers/tools.md

2. **Authentication**
   - Bearer Token Auth: https://gofastmcp.com/clients/auth/bearer.md
   - Auth Providers: https://gofastmcp.com/servers/auth/authentication.md
   - Token Verification: https://gofastmcp.com/servers/auth/token-verification.md

3. **Context & Logging**
   - MCP Context: https://gofastmcp.com/servers/context.md
   - Server Logging: https://gofastmcp.com/servers/logging.md
   - Progress Reporting: https://gofastmcp.com/servers/progress.md

4. **Testing**
   - Testing Your Server: https://gofastmcp.com/deployment/testing.md
   - FastMCP Client: https://gofastmcp.com/clients/client.md

5. **Deployment**
   - Running Your Server: https://gofastmcp.com/deployment/running-server.md
   - FastMCP CLI: https://gofastmcp.com/patterns/cli.md

## Success Criteria
- ✅ Single authentication at startup
- ✅ No re-authentication per request
- ✅ All existing functionality preserved
- ✅ Clean modular architecture
- ✅ Comprehensive test coverage
- ✅ MCP Context for client feedback
- ✅ Simple deployment without Docker

## Notes & Warnings
- **DO NOT** create new browser context for each request (loses cookies)
- **DO NOT** authenticate per request (unnecessary and slow)
- **DO NOT** authenticate on every server start (use persisted cookies)
- **DO** persist cookies to disk for reuse across server restarts
- **DO** validate cookies on startup and re-auth only if invalid
- **DO** create fresh browser instances for isolation
- **DO** handle cookie expiration gracefully (30+ day lifetime typical)
- **DO** store cookies securely in user's home directory

## Example Usage
```bash
# Start server
uv run python main.py

# Test with FastMCP client
uv run python -c "
import asyncio
from fastmcp import Client
from fastmcp.client.auth import BearerAuth

async def test():
    client = Client(
        'http://localhost:8000',
        auth=BearerAuth(token='your_access_token')
    )
    async with client:
        result = await client.call_tool('search', {'query': 'python fastmcp'})
        print(result)

asyncio.run(test())
"
```

## Cookie Persistence Benefits

For an MCP server that will be frequently started/stopped by various clients:

1. **Claude Desktop/Cursor**: Each tool invocation might start a new server instance
2. **Development**: Frequent restarts during testing
3. **System Reboots**: Cookies survive system restarts
4. **Multiple Clients**: All clients share the same persisted cookies

**Authentication Frequency:**
- First time ever: Authenticate with Kagi
- Next 30+ days: Zero authentication needed
- After expiry: Re-authenticate automatically

**Storage Location:**
- `~/.kagi_mcp/cookies.json` - User's home directory
- Permissions: 600 (user read/write only)
- Format: JSON with cookies + timestamp

---
*This plan ensures the MCP server only authenticates with Kagi once every ~30 days, not on every server start. Perfect for MCP clients that frequently start/stop the server.*


### Documentation

IMPORTANT: You don't know how to use the latest FastMCP! It's a VERY fast evolving project and changes a lot. 

So please use the `llms.txt` provided below and your fetch tool to fetch the ACTUAL documentation when its time to implement the relevant portion of the plan, because you only kinda have like a skeleton guide here!

<fastmcp_docs>
# FastMCP

## Docs

- [Changelog](https://gofastmcp.com/changelog.md)
- [Bearer Token Authentication](https://gofastmcp.com/clients/auth/bearer.md): Authenticate your FastMCP client with a Bearer token.
- [OAuth Authentication](https://gofastmcp.com/clients/auth/oauth.md): Authenticate your FastMCP client via OAuth 2.1.
- [The FastMCP Client](https://gofastmcp.com/clients/client.md): Programmatic client for interacting with MCP servers through a well-typed, Pythonic interface.
- [User Elicitation](https://gofastmcp.com/clients/elicitation.md): Handle server-initiated user input requests with structured schemas.
- [Server Logging](https://gofastmcp.com/clients/logging.md): Receive and handle log messages from MCP servers.
- [Message Handling](https://gofastmcp.com/clients/messages.md): Handle MCP messages, requests, and notifications with custom message handlers.
- [Progress Monitoring](https://gofastmcp.com/clients/progress.md): Handle progress notifications from long-running server operations.
- [Prompts](https://gofastmcp.com/clients/prompts.md): Use server-side prompt templates with automatic argument serialization.
- [Resource Operations](https://gofastmcp.com/clients/resources.md): Access static and templated resources from MCP servers.
- [Client Roots](https://gofastmcp.com/clients/roots.md): Provide local context and resource boundaries to MCP servers.
- [LLM Sampling](https://gofastmcp.com/clients/sampling.md): Handle server-initiated LLM sampling requests.
- [Tool Operations](https://gofastmcp.com/clients/tools.md): Discover and execute server-side tools with the FastMCP client.
- [Client Transports](https://gofastmcp.com/clients/transports.md): Configure how FastMCP Clients connect to and communicate with servers.
- [Community Showcase](https://gofastmcp.com/community/showcase.md): High-quality projects and examples from the FastMCP community
- [FastMCP Cloud](https://gofastmcp.com/deployment/fastmcp-cloud.md): The fastest way to deploy your MCP server
- [Running Your Server](https://gofastmcp.com/deployment/running-server.md): Learn how to run your FastMCP server locally for development and testing
- [Self-Hosted Remote MCP](https://gofastmcp.com/deployment/self-hosted.md): Deploy your FastMCP server as a remote MCP service accessible via URL
- [Project Configuration](https://gofastmcp.com/deployment/server-configuration.md): Use fastmcp.json for portable, declarative project configuration
- [Testing Your Server](https://gofastmcp.com/deployment/testing.md): Unit test your MCP servers with the FastMCP Client's deterministic testing capabilities
- [Installation](https://gofastmcp.com/getting-started/installation.md)
- [Quickstart](https://gofastmcp.com/getting-started/quickstart.md)
- [Welcome to FastMCP 2.0!](https://gofastmcp.com/getting-started/welcome.md): The fast, Pythonic way to build MCP servers and clients.
- [Anthropic API 🤝 FastMCP](https://gofastmcp.com/integrations/anthropic.md): Connect FastMCP servers to the Anthropic API
- [ASGI / Starlette 🤝 FastMCP](https://gofastmcp.com/integrations/asgi.md): Integrate FastMCP servers into ASGI applications
- [AuthKit 🤝 FastMCP](https://gofastmcp.com/integrations/authkit.md): Secure your FastMCP server with AuthKit by WorkOS
- [Azure (Microsoft Entra) OAuth 🤝 FastMCP](https://gofastmcp.com/integrations/azure.md): Secure your FastMCP server with Azure/Microsoft Entra OAuth
- [ChatGPT 🤝 FastMCP](https://gofastmcp.com/integrations/chatgpt.md): Connect FastMCP servers to ChatGPT Deep Research
- [Claude Code 🤝 FastMCP](https://gofastmcp.com/integrations/claude-code.md): Install and use FastMCP servers in Claude Code
- [Claude Desktop 🤝 FastMCP](https://gofastmcp.com/integrations/claude-desktop.md): Connect FastMCP servers to Claude Desktop
- [Cursor 🤝 FastMCP](https://gofastmcp.com/integrations/cursor.md): Install and use FastMCP servers in Cursor
- [Eunomia Authorization 🤝 FastMCP](https://gofastmcp.com/integrations/eunomia-authorization.md): Add policy-based authorization to your FastMCP servers with Eunomia
- [FastAPI 🤝 FastMCP](https://gofastmcp.com/integrations/fastapi.md): Integrate FastMCP with FastAPI applications
- [Gemini SDK 🤝 FastMCP](https://gofastmcp.com/integrations/gemini.md): Connect FastMCP servers to the Google Gemini SDK
- [GitHub OAuth 🤝 FastMCP](https://gofastmcp.com/integrations/github.md): Secure your FastMCP server with GitHub OAuth
- [Google OAuth 🤝 FastMCP](https://gofastmcp.com/integrations/google.md): Secure your FastMCP server with Google OAuth
- [MCP JSON Configuration 🤝 FastMCP](https://gofastmcp.com/integrations/mcp-json-configuration.md): Generate standard MCP configuration files for any compatible client
- [OpenAI API 🤝 FastMCP](https://gofastmcp.com/integrations/openai.md): Connect FastMCP servers to the OpenAI API
- [OpenAPI 🤝 FastMCP](https://gofastmcp.com/integrations/openapi.md): Generate MCP servers from any OpenAPI specification
- [Permit.io Authorization 🤝 FastMCP](https://gofastmcp.com/integrations/permit.md): Add fine-grained authorization to your FastMCP servers with Permit.io
- [WorkOS 🤝 FastMCP](https://gofastmcp.com/integrations/workos-oauth.md): Authenticate FastMCP servers with WorkOS Connect
- [FastMCP CLI](https://gofastmcp.com/patterns/cli.md): Learn how to use the FastMCP command-line interface
- [Contrib Modules](https://gofastmcp.com/patterns/contrib.md): Community-contributed modules extending FastMCP
- [Decorating Methods](https://gofastmcp.com/patterns/decorating-methods.md): Properly use instance methods, class methods, and static methods with FastMCP decorators.
- [Tool Transformation](https://gofastmcp.com/patterns/tool-transformation.md): Create enhanced tool variants with modified schemas, argument mappings, and custom behavior.
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-cli-__init__.md)
- [claude](https://gofastmcp.com/python-sdk/fastmcp-cli-claude.md)
- [cli](https://gofastmcp.com/python-sdk/fastmcp-cli-cli.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-cli-install-__init__.md)
- [claude_code](https://gofastmcp.com/python-sdk/fastmcp-cli-install-claude_code.md)
- [claude_desktop](https://gofastmcp.com/python-sdk/fastmcp-cli-install-claude_desktop.md)
- [cursor](https://gofastmcp.com/python-sdk/fastmcp-cli-install-cursor.md)
- [mcp_json](https://gofastmcp.com/python-sdk/fastmcp-cli-install-mcp_json.md)
- [shared](https://gofastmcp.com/python-sdk/fastmcp-cli-install-shared.md)
- [run](https://gofastmcp.com/python-sdk/fastmcp-cli-run.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-client-__init__.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-client-auth-__init__.md)
- [bearer](https://gofastmcp.com/python-sdk/fastmcp-client-auth-bearer.md)
- [oauth](https://gofastmcp.com/python-sdk/fastmcp-client-auth-oauth.md)
- [client](https://gofastmcp.com/python-sdk/fastmcp-client-client.md)
- [elicitation](https://gofastmcp.com/python-sdk/fastmcp-client-elicitation.md)
- [logging](https://gofastmcp.com/python-sdk/fastmcp-client-logging.md)
- [messages](https://gofastmcp.com/python-sdk/fastmcp-client-messages.md)
- [oauth_callback](https://gofastmcp.com/python-sdk/fastmcp-client-oauth_callback.md)
- [progress](https://gofastmcp.com/python-sdk/fastmcp-client-progress.md)
- [roots](https://gofastmcp.com/python-sdk/fastmcp-client-roots.md)
- [sampling](https://gofastmcp.com/python-sdk/fastmcp-client-sampling.md)
- [transports](https://gofastmcp.com/python-sdk/fastmcp-client-transports.md)
- [exceptions](https://gofastmcp.com/python-sdk/fastmcp-exceptions.md)
- [mcp_config](https://gofastmcp.com/python-sdk/fastmcp-mcp_config.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-prompts-__init__.md)
- [prompt](https://gofastmcp.com/python-sdk/fastmcp-prompts-prompt.md)
- [prompt_manager](https://gofastmcp.com/python-sdk/fastmcp-prompts-prompt_manager.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-resources-__init__.md)
- [resource](https://gofastmcp.com/python-sdk/fastmcp-resources-resource.md)
- [resource_manager](https://gofastmcp.com/python-sdk/fastmcp-resources-resource_manager.md)
- [template](https://gofastmcp.com/python-sdk/fastmcp-resources-template.md)
- [types](https://gofastmcp.com/python-sdk/fastmcp-resources-types.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-server-__init__.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-server-auth-__init__.md)
- [auth](https://gofastmcp.com/python-sdk/fastmcp-server-auth-auth.md)
- [oauth_proxy](https://gofastmcp.com/python-sdk/fastmcp-server-auth-oauth_proxy.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-server-auth-providers-__init__.md)
- [azure](https://gofastmcp.com/python-sdk/fastmcp-server-auth-providers-azure.md)
- [bearer](https://gofastmcp.com/python-sdk/fastmcp-server-auth-providers-bearer.md)
- [github](https://gofastmcp.com/python-sdk/fastmcp-server-auth-providers-github.md)
- [google](https://gofastmcp.com/python-sdk/fastmcp-server-auth-providers-google.md)
- [in_memory](https://gofastmcp.com/python-sdk/fastmcp-server-auth-providers-in_memory.md)
- [jwt](https://gofastmcp.com/python-sdk/fastmcp-server-auth-providers-jwt.md)
- [workos](https://gofastmcp.com/python-sdk/fastmcp-server-auth-providers-workos.md)
- [registry](https://gofastmcp.com/python-sdk/fastmcp-server-auth-registry.md)
- [context](https://gofastmcp.com/python-sdk/fastmcp-server-context.md)
- [dependencies](https://gofastmcp.com/python-sdk/fastmcp-server-dependencies.md)
- [elicitation](https://gofastmcp.com/python-sdk/fastmcp-server-elicitation.md)
- [http](https://gofastmcp.com/python-sdk/fastmcp-server-http.md)
- [low_level](https://gofastmcp.com/python-sdk/fastmcp-server-low_level.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-server-middleware-__init__.md)
- [error_handling](https://gofastmcp.com/python-sdk/fastmcp-server-middleware-error_handling.md)
- [logging](https://gofastmcp.com/python-sdk/fastmcp-server-middleware-logging.md)
- [middleware](https://gofastmcp.com/python-sdk/fastmcp-server-middleware-middleware.md)
- [rate_limiting](https://gofastmcp.com/python-sdk/fastmcp-server-middleware-rate_limiting.md)
- [timing](https://gofastmcp.com/python-sdk/fastmcp-server-middleware-timing.md)
- [openapi](https://gofastmcp.com/python-sdk/fastmcp-server-openapi.md)
- [proxy](https://gofastmcp.com/python-sdk/fastmcp-server-proxy.md)
- [server](https://gofastmcp.com/python-sdk/fastmcp-server-server.md)
- [settings](https://gofastmcp.com/python-sdk/fastmcp-settings.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-tools-__init__.md)
- [tool](https://gofastmcp.com/python-sdk/fastmcp-tools-tool.md)
- [tool_manager](https://gofastmcp.com/python-sdk/fastmcp-tools-tool_manager.md)
- [tool[<43;149;24M_transform](https://gofastmcp.com/python-sdk/fastmcp-tools-tool_transform.md)
- [__init__](https://gofastmcp.com/python-sdk/fastmcp-utilities-__init__.md)
- [cli](https://gofastmcp.com/python-sdk/fastmcp-utilities-cli.md)
- [components](https://gofastmcp.com/python-sdk/fastmcp-utilities-components.md)
- [exceptions](https://gofastmcp.com/python-sdk/fastmcp-utilities-exceptions.md)
- [http](https://gofastmcp.com/python-sdk/fastmcp-utilities-http.md)
- [inspect](https://gofastmcp.com/python-sdk/fastmcp-utilities-inspect.md)
- [json_schema](https://gofastmcp.com/python-sdk/fastmcp-utilities-json_schema.md)
- [json_schema_type](https://gofastmcp.com/python-sdk/fastmcp-utilities-json_schema_type.md)
- [logging](https://gofastmcp.com/python-sdk/fastmcp-utilities-logging.md)
- [mcp_config](https://gofastmcp.com/python-sdk/fastmcp-utilities-mcp_config.md)
- [openapi](https://gofastmcp.com/python-sdk/fastmcp-utilities-openapi.md)
- [tests](https://gofastmcp.com/python-sdk/fastmcp-utilities-tests.md)
- [types](https://gofastmcp.com/python-sdk/fastmcp-utilities-types.md)
- [Authentication](https://gofastmcp.com/servers/auth/authentication.md): Secure your FastMCP server with flexible authentication patterns, from simple API keys to full OAuth 2.1 integration with external identity providers.
- [Full OAuth Server](https://gofastmcp.com/servers/auth/full-oauth-server.md): Build a self-contained authentication system where your FastMCP server manages users, issues tokens, and validates them.
- [OAuth Proxy](https://gofastmcp[<35;149;25M.com/servers/auth/oauth-proxy.md): Enable authentication with OAuth providers that don't support Dynamic Client Registration.
- [Remote OAuth](https://gofastmcp.com/servers/auth/remote-oauth.md): Integrate your FastMCP server with external identity providers like WorkOS, Auth0, and corporate SSO systems.
- [Token Verification](https://gofastmcp.com/servers/auth/token-verification.md): Protect your server by validating bearer tokens issued by external systems.
- [Server Composition](https://gofastmcp.com/servers/composition.md): Combine multiple FastMCP servers into a single, larger application using mounting and importing.
- [MCP Context](https://gofastmcp.com/servers/context.md): Access MCP capabilities like logging, progress, and resources within your MCP objects.
- [User Elicitation](https://gofastmcp.com/servers/elicitation.md): Request structured input from users during tool execution through the MCP context.
- [Server Logging](https://gofastmcp.com/servers/logging.md): Send log messages back to MCP clients through the context.
- [MCP Middleware](https://gofastmcp.com/servers/middleware.md): Add cross-cutting functionality to your MCP server with middleware that can inspect, modify, and respond to all MCP requests and responses.
- [Progress Reporting](https://gofastmcp.com/servers/progress.md): Update clients on the progress of long-running operations through the MCP context.
- [Prompts](https://gofastmcp.com/servers/prompts.md): Create reusable, parameterized prompt templates for MCP clients.
- [Proxy Servers](https://gofastmcp.com/servers/proxy.md): Use FastMCP to act as an intermediary or change transport for other MCP servers.
- [Resources & Templates](https://gofastmcp.com/servers/resources.md): Expose data sources and dynamic content generators to your MCP client.
- [LLM Sampling](https://gofastmcp.com/servers/sampling.md): Request the client's LLM to generate text based on provided messages through the MCP context.
- [The FastMCP Server](https://gofastmcp.com/servers/server.md): The core FastMCP server class for building MCP applications with tools, resources, and prompts.
- [Tools](https://gofastmcp.com/servers/tools.md): Expose functions as executable capabilities for your MCP client.
- [How to Create an MCP Server in Python](https://gofastmcp.com/tu[<35;150;26Mtorials/create-mcp-server.md): A step-by-step guide to building a Model Context Protocol (MCP) server using Python and FastMCP, from basic tools to dynamic resources.
- [What is the Model Context Protocol (MCP)?](https://gofastmcp.com/tutorials/mcp.md): An introduction to the core concepts of the Model Context Protocol (MCP), explaining what it is, why it's useful, and how it works.
- [How to Connect an LLM to a REST API](https://gofastmcp.com/tutorials/rest-api.md): A step-by-step guide to making any REST API with an OpenAPI spec available to LLMs using FastMCP.
- [FastMCP Updates](https://gofastmcp.com/updates.md)
</fastmcp_docs>
