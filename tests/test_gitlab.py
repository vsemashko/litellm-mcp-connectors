"""Tests for GitLab MCP connector."""

import pytest
from fastapi.testclient import TestClient
from connectors.gitlab.server import GitLabMCPServer
from shared.utils.config import Settings


@pytest.fixture
def gitlab_server(test_settings: Settings) -> GitLabMCPServer:
    """Create GitLab MCP server instance.

    Args:
        test_settings: Test settings

    Returns:
        GitLab MCP server instance
    """
    return GitLabMCPServer(test_settings)


@pytest.fixture
def client(gitlab_server: GitLabMCPServer) -> TestClient:
    """Create test client.

    Args:
        gitlab_server: GitLab MCP server instance

    Returns:
        Test client
    """
    return TestClient(gitlab_server.app)


def test_health_check(client: TestClient) -> None:
    """Test health check endpoint.

    Args:
        client: Test client
    """
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "server": "gitlab-mcp"}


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
    assert "list_projects" in tool_names
    assert "get_project" in tool_names
    assert "search_code" in tool_names
    assert "create_issue" in tool_names
    assert "list_merge_requests" in tool_names
    assert "get_pipeline" in tool_names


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
    assert "gitlab://projects" in resource_uris
