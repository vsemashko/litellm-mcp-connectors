"""Jira MCP Server implementation."""

import asyncio
from typing import Any, Optional
from fastapi import FastAPI, Depends
from fastapi.responses import JSONResponse
from atlassian import Jira
import structlog

from shared.auth.oauth import OAuth2Handler, OAuth2Config
from shared.auth.bearer import BearerTokenValidator
from shared.utils.config import Settings
from shared.utils.logging import setup_logging

logger = structlog.get_logger()


class JiraMCPServer:
    """MCP Server for Jira integration."""

    def __init__(self, settings: Settings):
        """Initialize Jira MCP server.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.app = FastAPI(title="Jira MCP Server", version="1.0.0")
        self.oauth_handler: Optional[OAuth2Handler] = None
        self.token_validator = BearerTokenValidator(settings.litellm_master_key)

        # Set up routes
        self._setup_routes()

    def _setup_routes(self) -> None:
        """Set up FastAPI routes for MCP protocol."""

        @self.app.get("/health")
        async def health() -> dict:
            """Health check endpoint."""
            return {"status": "healthy", "server": "jira-mcp"}

        @self.app.post("/mcp")
        async def mcp_endpoint(
            request: dict, token_info: dict = Depends(self.token_validator.validate_token)
        ) -> JSONResponse:
            """Main MCP endpoint for handling tool calls.

            Args:
                request: MCP request payload
                token_info: Validated token information

            Returns:
                MCP response
            """
            try:
                method = request.get("method")
                params = request.get("params", {})

                if method == "tools/list":
                    return JSONResponse(content=self._list_tools())
                elif method == "tools/call":
                    tool_name = params.get("name")
                    arguments = params.get("arguments", {})
                    result = await self._call_tool(tool_name, arguments)
                    return JSONResponse(content=result)
                elif method == "resources/list":
                    return JSONResponse(content=self._list_resources())
                elif method == "resources/read":
                    uri = params.get("uri")
                    result = await self._read_resource(uri)
                    return JSONResponse(content=result)
                else:
                    return JSONResponse(
                        content={"error": f"Unknown method: {method}"}, status_code=400
                    )
            except Exception as e:
                logger.error("Error processing MCP request", error=str(e))
                return JSONResponse(content={"error": str(e)}, status_code=500)

    def _list_tools(self) -> dict:
        """List available Jira tools.

        Returns:
            Tools list response
        """
        return {
            "tools": [
                {
                    "name": "search_issues",
                    "description": "Search Jira issues using JQL",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "jql": {"type": "string", "description": "JQL query string"},
                            "max_results": {"type": "integer", "default": 50},
                        },
                        "required": ["jql"],
                    },
                },
                {
                    "name": "get_issue",
                    "description": "Get details of a specific Jira issue",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "issue_key": {
                                "type": "string",
                                "description": "Issue key (e.g., PROJ-123)",
                            }
                        },
                        "required": ["issue_key"],
                    },
                },
                {
                    "name": "create_issue",
                    "description": "Create a new Jira issue",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "project": {"type": "string"},
                            "summary": {"type": "string"},
                            "description": {"type": "string"},
                            "issue_type": {"type": "string"},
                        },
                        "required": ["project", "summary", "issue_type"],
                    },
                },
                {
                    "name": "update_issue",
                    "description": "Update an existing Jira issue",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "issue_key": {"type": "string"},
                            "fields": {"type": "object"},
                        },
                        "required": ["issue_key", "fields"],
                    },
                },
                {
                    "name": "add_comment",
                    "description": "Add a comment to a Jira issue",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "issue_key": {"type": "string"},
                            "comment": {"type": "string"},
                        },
                        "required": ["issue_key", "comment"],
                    },
                },
            ]
        }

    def _list_resources(self) -> dict:
        """List available Jira resources.

        Returns:
            Resources list response
        """
        return {
            "resources": [
                {
                    "uri": "jira://projects",
                    "name": "projects",
                    "description": "List of accessible Jira projects",
                    "mimeType": "application/json",
                },
                {
                    "uri": "jira://issue_types",
                    "name": "issue_types",
                    "description": "Available issue types",
                    "mimeType": "application/json",
                },
            ]
        }

    async def _get_jira_client(self) -> Jira:
        """Get authenticated Jira client.

        Returns:
            Authenticated Jira client
        """
        if not self.oauth_handler:
            oauth_config = OAuth2Config(
                client_id=self.settings.jira_oauth_client_id,
                client_secret=self.settings.jira_oauth_client_secret,
                token_url=self.settings.jira_token_url,
                scopes=["read:jira-work", "write:jira-work"],
            )
            self.oauth_handler = OAuth2Handler(oauth_config)
            await self.oauth_handler.__aenter__()

        token = await self.oauth_handler.get_access_token()
        return Jira(url=self.settings.jira_url, token=token)

    async def _call_tool(self, tool_name: str, arguments: dict) -> dict:
        """Call a Jira tool.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        logger.info("Calling Jira tool", tool=tool_name, arguments=arguments)

        try:
            jira = await self._get_jira_client()

            if tool_name == "search_issues":
                jql = arguments["jql"]
                max_results = arguments.get("max_results", 50)
                issues = jira.jql(jql, limit=max_results)
                return {"content": [{"type": "text", "text": str(issues)}]}

            elif tool_name == "get_issue":
                issue_key = arguments["issue_key"]
                issue = jira.issue(issue_key)
                return {"content": [{"type": "text", "text": str(issue)}]}

            elif tool_name == "create_issue":
                fields = {
                    "project": {"key": arguments["project"]},
                    "summary": arguments["summary"],
                    "description": arguments.get("description", ""),
                    "issuetype": {"name": arguments["issue_type"]},
                }
                issue = jira.create_issue(fields=fields)
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Created issue: {issue['key']}",
                        }
                    ]
                }

            elif tool_name == "update_issue":
                issue_key = arguments["issue_key"]
                fields = arguments["fields"]
                jira.update_issue_field(issue_key, fields)
                return {
                    "content": [
                        {"type": "text", "text": f"Updated issue: {issue_key}"}
                    ]
                }

            elif tool_name == "add_comment":
                issue_key = arguments["issue_key"]
                comment = arguments["comment"]
                jira.issue_add_comment(issue_key, comment)
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Added comment to issue: {issue_key}",
                        }
                    ]
                }

            else:
                return {"error": f"Unknown tool: {tool_name}"}

        except Exception as e:
            logger.error("Error calling Jira tool", tool=tool_name, error=str(e))
            return {"error": str(e)}

    async def _read_resource(self, uri: str) -> dict:
        """Read a Jira resource.

        Args:
            uri: Resource URI

        Returns:
            Resource data
        """
        try:
            jira = await self._get_jira_client()

            if uri == "jira://projects":
                projects = jira.projects()
                return {
                    "contents": [
                        {
                            "uri": uri,
                            "mimeType": "application/json",
                            "text": str(projects),
                        }
                    ]
                }

            elif uri == "jira://issue_types":
                issue_types = jira.issue_types()
                return {
                    "contents": [
                        {
                            "uri": uri,
                            "mimeType": "application/json",
                            "text": str(issue_types),
                        }
                    ]
                }

            else:
                return {"error": f"Unknown resource: {uri}"}

        except Exception as e:
            logger.error("Error reading Jira resource", uri=uri, error=str(e))
            return {"error": str(e)}

    async def cleanup(self) -> None:
        """Cleanup resources."""
        if self.oauth_handler:
            await self.oauth_handler.__aexit__(None, None, None)


def create_app() -> FastAPI:
    """Create and configure the Jira MCP server application.

    Returns:
        Configured FastAPI application
    """
    settings = Settings()
    setup_logging(settings.log_level, settings.json_logs)

    server = JiraMCPServer(settings)
    return server.app


# For running with uvicorn
app = create_app()
