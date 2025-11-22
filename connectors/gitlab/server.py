"""GitLab MCP Server implementation."""

from typing import Any, Optional
from fastapi import FastAPI, Depends
from fastapi.responses import JSONResponse
import gitlab
import structlog

from shared.auth.oauth import OAuth2Handler, OAuth2Config
from shared.auth.bearer import BearerTokenValidator
from shared.utils.config import Settings
from shared.utils.logging import setup_logging

logger = structlog.get_logger()


class GitLabMCPServer:
    """MCP Server for GitLab integration."""

    def __init__(self, settings: Settings):
        """Initialize GitLab MCP server.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.app = FastAPI(title="GitLab MCP Server", version="1.0.0")
        self.oauth_handler: Optional[OAuth2Handler] = None
        self.token_validator = BearerTokenValidator(settings.litellm_master_key)
        self.gitlab_client: Optional[gitlab.Gitlab] = None

        # Set up routes
        self._setup_routes()

    def _setup_routes(self) -> None:
        """Set up FastAPI routes for MCP protocol."""

        @self.app.get("/health")
        async def health() -> dict:
            """Health check endpoint."""
            return {"status": "healthy", "server": "gitlab-mcp"}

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
        """List available GitLab tools.

        Returns:
            Tools list response
        """
        return {
            "tools": [
                {
                    "name": "list_projects",
                    "description": "List accessible GitLab projects",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "search": {"type": "string"},
                            "visibility": {
                                "type": "string",
                                "enum": ["public", "private", "internal"],
                            },
                        },
                    },
                },
                {
                    "name": "get_project",
                    "description": "Get GitLab project details",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"project_id": {"type": "string"}},
                        "required": ["project_id"],
                    },
                },
                {
                    "name": "search_code",
                    "description": "Search code across repositories",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string"},
                            "project_id": {"type": "string"},
                        },
                        "required": ["query"],
                    },
                },
                {
                    "name": "create_issue",
                    "description": "Create a GitLab issue",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "project_id": {"type": "string"},
                            "title": {"type": "string"},
                            "description": {"type": "string"},
                        },
                        "required": ["project_id", "title"],
                    },
                },
                {
                    "name": "list_merge_requests",
                    "description": "List merge requests for a project",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "project_id": {"type": "string"},
                            "state": {
                                "type": "string",
                                "enum": ["opened", "closed", "merged"],
                            },
                        },
                        "required": ["project_id"],
                    },
                },
                {
                    "name": "get_pipeline",
                    "description": "Get CI/CD pipeline status",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "project_id": {"type": "string"},
                            "pipeline_id": {"type": "string"},
                        },
                        "required": ["project_id", "pipeline_id"],
                    },
                },
            ]
        }

    def _list_resources(self) -> dict:
        """List available GitLab resources.

        Returns:
            Resources list response
        """
        return {
            "resources": [
                {
                    "uri": "gitlab://projects",
                    "name": "projects",
                    "description": "List of accessible GitLab projects",
                    "mimeType": "application/json",
                }
            ]
        }

    async def _get_gitlab_client(self) -> gitlab.Gitlab:
        """Get authenticated GitLab client.

        Returns:
            Authenticated GitLab client
        """
        if not self.oauth_handler:
            oauth_config = OAuth2Config(
                client_id=self.settings.gitlab_oauth_client_id,
                client_secret=self.settings.gitlab_oauth_client_secret,
                token_url=self.settings.gitlab_token_url,
                scopes=["api", "read_repository", "write_repository"],
            )
            self.oauth_handler = OAuth2Handler(oauth_config)
            await self.oauth_handler.__aenter__()

        token = await self.oauth_handler.get_access_token()
        return gitlab.Gitlab(self.settings.gitlab_url, oauth_token=token)

    async def _call_tool(self, tool_name: str, arguments: dict) -> dict:
        """Call a GitLab tool.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        logger.info("Calling GitLab tool", tool=tool_name, arguments=arguments)

        try:
            gl = await self._get_gitlab_client()

            if tool_name == "list_projects":
                search = arguments.get("search")
                visibility = arguments.get("visibility")

                params = {}
                if search:
                    params["search"] = search
                if visibility:
                    params["visibility"] = visibility

                projects = gl.projects.list(**params)
                project_data = [
                    {"id": p.id, "name": p.name, "description": p.description}
                    for p in projects
                ]
                return {"content": [{"type": "text", "text": str(project_data)}]}

            elif tool_name == "get_project":
                project_id = arguments["project_id"]
                project = gl.projects.get(project_id)
                return {"content": [{"type": "text", "text": str(project.asdict())}]}

            elif tool_name == "search_code":
                query = arguments["query"]
                project_id = arguments.get("project_id")

                if project_id:
                    project = gl.projects.get(project_id)
                    results = project.search("blobs", query)
                else:
                    results = gl.search("blobs", query)

                return {"content": [{"type": "text", "text": str(results)}]}

            elif tool_name == "create_issue":
                project_id = arguments["project_id"]
                title = arguments["title"]
                description = arguments.get("description", "")

                project = gl.projects.get(project_id)
                issue = project.issues.create({"title": title, "description": description})
                return {
                    "content": [
                        {"type": "text", "text": f"Created issue #{issue.iid}: {title}"}
                    ]
                }

            elif tool_name == "list_merge_requests":
                project_id = arguments["project_id"]
                state = arguments.get("state", "opened")

                project = gl.projects.get(project_id)
                mrs = project.mergerequests.list(state=state)
                mr_data = [
                    {"iid": mr.iid, "title": mr.title, "state": mr.state} for mr in mrs
                ]
                return {"content": [{"type": "text", "text": str(mr_data)}]}

            elif tool_name == "get_pipeline":
                project_id = arguments["project_id"]
                pipeline_id = arguments["pipeline_id"]

                project = gl.projects.get(project_id)
                pipeline = project.pipelines.get(pipeline_id)
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Pipeline #{pipeline.id}: Status={pipeline.status}",
                        }
                    ]
                }

            else:
                return {"error": f"Unknown tool: {tool_name}"}

        except Exception as e:
            logger.error("Error calling GitLab tool", tool=tool_name, error=str(e))
            return {"error": str(e)}

    async def _read_resource(self, uri: str) -> dict:
        """Read a GitLab resource.

        Args:
            uri: Resource URI

        Returns:
            Resource data
        """
        try:
            gl = await self._get_gitlab_client()

            if uri == "gitlab://projects":
                projects = gl.projects.list()
                project_data = [
                    {"id": p.id, "name": p.name, "description": p.description}
                    for p in projects
                ]
                return {
                    "contents": [
                        {
                            "uri": uri,
                            "mimeType": "application/json",
                            "text": str(project_data),
                        }
                    ]
                }

            else:
                return {"error": f"Unknown resource: {uri}"}

        except Exception as e:
            logger.error("Error reading GitLab resource", uri=uri, error=str(e))
            return {"error": str(e)}

    async def cleanup(self) -> None:
        """Cleanup resources."""
        if self.oauth_handler:
            await self.oauth_handler.__aexit__(None, None, None)


def create_app() -> FastAPI:
    """Create and configure the GitLab MCP server application.

    Returns:
        Configured FastAPI application
    """
    settings = Settings()
    setup_logging(settings.log_level, settings.json_logs)

    server = GitLabMCPServer(settings)
    return server.app


# For running with uvicorn
app = create_app()
