"""OAuth 2.0 authentication handler for MCP servers."""

import time
from typing import Optional, Dict, Any
from authlib.integrations.httpx_client import AsyncOAuth2Client
from pydantic import BaseModel
import httpx


class OAuth2Config(BaseModel):
    """OAuth 2.0 configuration."""

    client_id: str
    client_secret: str
    token_url: str
    scopes: list[str]
    token_endpoint_auth_method: str = "client_secret_post"


class OAuth2Token(BaseModel):
    """OAuth 2.0 token data."""

    access_token: str
    token_type: str
    expires_in: int
    refresh_token: Optional[str] = None
    scope: Optional[str] = None
    expires_at: float


class OAuth2Handler:
    """Handle OAuth 2.0 authentication for MCP servers."""

    def __init__(self, config: OAuth2Config):
        """Initialize OAuth2 handler.

        Args:
            config: OAuth2 configuration
        """
        self.config = config
        self.client: Optional[AsyncOAuth2Client] = None
        self._token: Optional[OAuth2Token] = None

    async def __aenter__(self) -> "OAuth2Handler":
        """Async context manager entry."""
        self.client = AsyncOAuth2Client(
            client_id=self.config.client_id,
            client_secret=self.config.client_secret,
            token_endpoint_auth_method=self.config.token_endpoint_auth_method,
        )
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager exit."""
        if self.client:
            await self.client.aclose()

    async def get_access_token(self) -> str:
        """Get a valid access token, refreshing if necessary.

        Returns:
            Valid access token

        Raises:
            RuntimeError: If token cannot be obtained
        """
        if self._token and not self._is_token_expired():
            return self._token.access_token

        await self._fetch_token()
        if not self._token:
            raise RuntimeError("Failed to obtain access token")

        return self._token.access_token

    async def _fetch_token(self) -> None:
        """Fetch a new access token using client credentials."""
        if not self.client:
            raise RuntimeError("OAuth2 client not initialized")

        try:
            token_response = await self.client.fetch_token(
                url=self.config.token_url,
                grant_type="client_credentials",
                scope=" ".join(self.config.scopes),
            )

            self._token = OAuth2Token(
                access_token=token_response["access_token"],
                token_type=token_response.get("token_type", "Bearer"),
                expires_in=token_response["expires_in"],
                refresh_token=token_response.get("refresh_token"),
                scope=token_response.get("scope"),
                expires_at=time.time() + token_response["expires_in"],
            )
        except Exception as e:
            raise RuntimeError(f"Failed to fetch OAuth2 token: {e}") from e

    def _is_token_expired(self) -> bool:
        """Check if the current token is expired.

        Returns:
            True if token is expired or will expire in the next 60 seconds
        """
        if not self._token:
            return True

        # Consider token expired if it expires in the next 60 seconds
        return time.time() >= (self._token.expires_at - 60)

    async def make_authenticated_request(
        self, method: str, url: str, **kwargs: Any
    ) -> httpx.Response:
        """Make an authenticated HTTP request.

        Args:
            method: HTTP method
            url: Request URL
            **kwargs: Additional request arguments

        Returns:
            HTTP response
        """
        token = await self.get_access_token()
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {token}"

        if not self.client:
            raise RuntimeError("OAuth2 client not initialized")

        return await self.client.request(method, url, headers=headers, **kwargs)
