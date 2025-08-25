"""Bearer token authentication for the Kagi MCP server."""

from fastmcp.server.auth.providers.jwt import StaticTokenVerifier


def create_bearer_auth(access_token: str) -> StaticTokenVerifier:
    """
    Create a bearer token authentication provider.
    
    Args:
        access_token: The valid access token for MCP client authentication
        
    Returns:
        StaticTokenVerifier configured with the access token
    """
    return StaticTokenVerifier(
        tokens={
            access_token: {
                "client_id": "kagi-mcp-client",
                "scopes": ["search", "fetch"]
            }
        },
        required_scopes=["search"]  # At minimum, client needs search scope
    )