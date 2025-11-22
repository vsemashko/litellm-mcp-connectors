"""Tests for Jira MCP connector."""

import pytest
from fastapi.testclient import TestClient
from connectors.jira.server import JiraMCPServer
from shared.utils.config import Settings


@pytest.fixture
def jira_server(test_settings: Settings) -> JiraMCPServer:
    """Create Jira MCP server instance.

    Args:
        test_settings: Test settings

    Returns:
        Jira MCP server instance
    """
    return JiraMCPServer(test_settings)


@pytest.fixture
def client(jira_server: JiraMCPServer) -> TestClient:
    """Create test client.

    Args:
        jira_server: Jira MCP server instance

    Returns:
        Test client
    """
    return TestClient(jira_server.app)


def test_health_check(client: TestClient) -> None:
    """Test health check endpoint.

    Args:
        client: Test client
    """
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "server": "jira-mcp"}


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
    assert "search_issues" in tool_names
    assert "get_issue" in tool_names
    assert "create_issue" in tool_names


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
    assert "jira://projects" in resource_uris
    assert "jira://issue_types" in resource_uris


def test_unknown_method(client: TestClient, auth_headers: dict) -> None:
    """Test handling of unknown method.

    Args:
        client: Test client
        auth_headers: Authentication headers
    """
    response = client.post(
        "/mcp", json={"method": "unknown/method"}, headers=auth_headers
    )
    assert response.status_code == 400
    assert "error" in response.json()
