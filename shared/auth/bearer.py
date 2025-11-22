"""Bearer token validation for MCP server requests."""

from typing import Optional
from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import structlog

logger = structlog.get_logger()

security = HTTPBearer()


class BearerTokenValidator:
    """Validate bearer tokens for MCP server requests."""

    def __init__(self, master_key: Optional[str] = None):
        """Initialize bearer token validator.

        Args:
            master_key: Master key for validation (optional)
        """
        self.master_key = master_key

    async def validate_token(
        self, credentials: HTTPAuthorizationCredentials = Security(security)
    ) -> dict:
        """Validate bearer token from request.

        Args:
            credentials: HTTP authorization credentials

        Returns:
            Token validation result with metadata

        Raises:
            HTTPException: If token is invalid
        """
        token = credentials.credentials

        # If master key is configured, validate against it
        if self.master_key:
            if token != self.master_key:
                logger.warning("Invalid bearer token provided")
                raise HTTPException(
                    status_code=401, detail="Invalid authentication credentials"
                )

        # In production, this would validate against a database of virtual keys
        # For now, we return basic token info
        return {
            "valid": True,
            "token": token,
            "user_id": "default_user",  # Would come from token lookup
            "team_id": "default_team",  # Would come from token lookup
        }

    def validate_token_sync(self, token: str) -> bool:
        """Synchronously validate a token.

        Args:
            token: Bearer token to validate

        Returns:
            True if token is valid
        """
        if self.master_key:
            return token == self.master_key
        return True  # In development mode, accept any token
