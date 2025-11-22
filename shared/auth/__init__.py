"""Authentication modules for MCP connectors."""

from .oauth import OAuth2Handler
from .bearer import BearerTokenValidator

__all__ = ["OAuth2Handler", "BearerTokenValidator"]
