"""Tests for Notion MCP connector."""

import pytest
from fastapi.testclient import TestClient
from connectors.notion.server import NotionMCPServer
from shared.utils.config import Settings


@pytest.fixture
def notion_server(test_settings: Settings) -> NotionMCPServer:
    """Create Notion MCP server instance.

    Args:
        test_settings: Test settings

    Returns:
        Notion MCP server instance
    """
    return NotionMCPServer(test_settings)


@pytest.fixture
def client(notion_server: NotionMCPServer) -> TestClient:
    """Create test client.

    Args:
        notion_server: Notion MCP server instance

    Returns:
        Test client
    """
    return TestClient(notion_server.app)


def test_health_check(client: TestClient) -> None:
    """Test health check endpoint.

    Args:
        client: Test client
    """
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "server": "notion-mcp"}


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
    assert "search_pages" in tool_names
    assert "get_page" in tool_names
    assert "create_page" in tool_names
    assert "query_database" in tool_names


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
    assert "notion://databases" in resource_uris
