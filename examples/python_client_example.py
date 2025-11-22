"""Example Python client for interacting with MCP connectors."""

import asyncio
import httpx
from typing import Any, Dict


class MCPClient:
    """Client for interacting with MCP servers."""

    def __init__(self, base_url: str, auth_token: str):
        """Initialize MCP client.

        Args:
            base_url: Base URL of the MCP server
            auth_token: Authentication token
        """
        self.base_url = base_url
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {auth_token}",
        }

    async def list_tools(self) -> Dict[str, Any]:
        """List available tools.

        Returns:
            Tools list response
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/mcp",
                headers=self.headers,
                json={"method": "tools/list"},
            )
            response.raise_for_status()
            return response.json()

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool.

        Args:
            name: Tool name
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/mcp",
                headers=self.headers,
                json={
                    "method": "tools/call",
                    "params": {"name": name, "arguments": arguments},
                },
            )
            response.raise_for_status()
            return response.json()

    async def list_resources(self) -> Dict[str, Any]:
        """List available resources.

        Returns:
            Resources list response
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/mcp",
                headers=self.headers,
                json={"method": "resources/list"},
            )
            response.raise_for_status()
            return response.json()


async def main() -> None:
    """Main example function."""
    # Configuration
    auth_token = "sk-1234567890abcdef"  # Replace with your actual token

    # Example 1: Jira
    print("=== Jira MCP Examples ===\n")
    jira_client = MCPClient("http://localhost:8001", auth_token)

    # List Jira tools
    tools = await jira_client.list_tools()
    print("Available Jira tools:")
    for tool in tools["tools"]:
        print(f"  - {tool['name']}: {tool['description']}")
    print()

    # Search Jira issues (will fail if not authenticated, just for demo)
    try:
        result = await jira_client.call_tool(
            "search_issues", {"jql": "project = PROJ AND status = Open", "max_results": 5}
        )
        print("Search results:", result)
    except Exception as e:
        print(f"Search failed (expected without proper auth): {e}")
    print()

    # Example 2: Notion
    print("=== Notion MCP Examples ===\n")
    notion_client = MCPClient("http://localhost:8002", auth_token)

    # List Notion tools
    tools = await notion_client.list_tools()
    print("Available Notion tools:")
    for tool in tools["tools"]:
        print(f"  - {tool['name']}: {tool['description']}")
    print()

    # Example 3: GitLab
    print("=== GitLab MCP Examples ===\n")
    gitlab_client = MCPClient("http://localhost:8003", auth_token)

    # List GitLab tools
    tools = await gitlab_client.list_tools()
    print("Available GitLab tools:")
    for tool in tools["tools"]:
        print(f"  - {tool['name']}: {tool['description']}")
    print()

    # Example 4: Slack
    print("=== Slack MCP Examples ===\n")
    slack_client = MCPClient("http://localhost:8004", auth_token)

    # List Slack tools
    tools = await slack_client.list_tools()
    print("Available Slack tools:")
    for tool in tools["tools"]:
        print(f"  - {tool['name']}: {tool['description']}")
    print()


if __name__ == "__main__":
    asyncio.run(main())
