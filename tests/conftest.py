"""Pytest configuration and fixtures."""

import pytest
from typing import AsyncGenerator
from fastapi.testclient import TestClient
from shared.utils.config import Settings


@pytest.fixture
def test_settings() -> Settings:
    """Create test settings.

    Returns:
        Test settings instance
    """
    return Settings(
        litellm_master_key="test-key",
        jira_url="https://test.atlassian.net",
        jira_oauth_client_id="test-jira-id",
        jira_oauth_client_secret="test-jira-secret",
        notion_oauth_client_id="test-notion-id",
        notion_oauth_client_secret="test-notion-secret",
        gitlab_url="https://gitlab.com",
        gitlab_oauth_client_id="test-gitlab-id",
        gitlab_oauth_client_secret="test-gitlab-secret",
        slack_oauth_client_id="test-slack-id",
        slack_oauth_client_secret="test-slack-secret",
        log_level="DEBUG",
        environment="test",
    )


@pytest.fixture
def auth_headers() -> dict:
    """Create authentication headers.

    Returns:
        Authentication headers dictionary
    """
    return {"Authorization": "Bearer test-key"}
