"""Tests for authentication modules."""

import pytest
from shared.auth.oauth import OAuth2Config, OAuth2Handler
from shared.auth.bearer import BearerTokenValidator


def test_oauth2_config_creation() -> None:
    """Test OAuth2Config creation."""
    config = OAuth2Config(
        client_id="test-id",
        client_secret="test-secret",
        token_url="https://example.com/token",
        scopes=["read", "write"],
    )

    assert config.client_id == "test-id"
    assert config.client_secret == "test-secret"
    assert config.token_url == "https://example.com/token"
    assert config.scopes == ["read", "write"]
    assert config.token_endpoint_auth_method == "client_secret_post"


def test_bearer_token_validator_creation() -> None:
    """Test BearerTokenValidator creation."""
    validator = BearerTokenValidator(master_key="test-master-key")
    assert validator.master_key == "test-master-key"


def test_bearer_token_validator_sync_validation() -> None:
    """Test synchronous token validation."""
    validator = BearerTokenValidator(master_key="valid-key")

    # Valid token
    assert validator.validate_token_sync("valid-key") is True

    # Invalid token
    assert validator.validate_token_sync("invalid-key") is False


def test_bearer_token_validator_no_master_key() -> None:
    """Test validator without master key (development mode)."""
    validator = BearerTokenValidator()

    # Any token is valid in development mode
    assert validator.validate_token_sync("any-token") is True
