"""Tests for Slack MCP connector."""

import pytest
from fastapi.testclient import TestClient
from connectors.slack.server import SlackMCPServer
from shared.utils.config import Settings


@pytest.fixture
def slack_server(test_settings: Settings) -> SlackMCPServer:
    """Create Slack MCP server instance.

    Args:
        test_settings: Test settings

    Returns:
        Slack MCP server instance
    """
    return SlackMCPServer(test_settings)


@pytest.fixture
def client(slack_server: SlackMCPServer) -> TestClient:
    """Create test client.

    Args:
        slack_server: Slack MCP server instance

    Returns:
        Test client
    """
    return TestClient(slack_server.app)


def test_health_check(client: TestClient) -> None:
    """Test health check endpoint.

    Args:
        client: Test client
    """
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "server": "slack-mcp"}


def test_list_tools(client: TestClient, auth_headers: dict) -> None:
    """Test listing available tools.

    Args:
        client: Test client
        auth_headers: Authentication headers
    """
    response = client.post(
        "/mcp", json={"method": "tools/list"}, headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert "tools" in data
    assert len(data["tools"]) > 0

    # Check that expected tools are present
    tool_names = [tool["name"] for tool in data["tools"]]
    assert "list_channels" in tool_names
    assert "send_message" in tool_names
    assert "get_channel_history" in tool_names
    assert "search_messages" in tool_names
    assert "get_user_info" in tool_names


def test_list_resources(client: TestClient, auth_headers: dict) -> None:
    """Test listing available resources.

    Args:
        client: Test client
        auth_headers: Authentication headers
    """
    response = client.post(
        "/mcp", json={"method": "resources/list"}, headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert "resources" in data
    assert len(data["resources"]) > 0

    # Check that expected resources are present
    resource_uris = [resource["uri"] for resource in data["resources"]]
    assert "slack://channels" in resource_uris
    assert "slack://users" in resource_uris
