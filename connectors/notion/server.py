"""Notion MCP Server implementation."""

from typing import Any, Optional
from fastapi import FastAPI, Depends
from fastapi.responses import JSONResponse
from notion_client import AsyncClient
import structlog

from shared.auth.oauth import OAuth2Handler, OAuth2Config
from shared.auth.bearer import BearerTokenValidator
from shared.utils.config import Settings
from shared.utils.logging import setup_logging

logger = structlog.get_logger()


class NotionMCPServer:
    """MCP Server for Notion integration."""

    def __init__(self, settings: Settings):
        """Initialize Notion MCP server.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.app = FastAPI(title="Notion MCP Server", version="1.0.0")
        self.oauth_handler: Optional[OAuth2Handler] = None
        self.token_validator = BearerTokenValidator(settings.litellm_master_key)
        self.notion_client: Optional[AsyncClient] = None

        # Set up routes
        self._setup_routes()

    def _setup_routes(self) -> None:
        """Set up FastAPI routes for MCP protocol."""

        @self.app.get("/health")
        async def health() -> dict:
            """Health check endpoint."""
            return {"status": "healthy", "server": "notion-mcp"}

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
        """List available Notion tools.

        Returns:
            Tools list response
        """
        return {
            "tools": [
                {
                    "name": "search_pages",
                    "description": "Search Notion pages",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Search query"},
                            "filter": {
                                "type": "object",
                                "description": "Optional filter object",
                            },
                        },
                        "required": ["query"],
                    },
                },
                {
                    "name": "get_page",
                    "description": "Retrieve a Notion page by ID",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"page_id": {"type": "string"}},
                        "required": ["page_id"],
                    },
                },
                {
                    "name": "create_page",
                    "description": "Create a new Notion page",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "parent_id": {"type": "string"},
                            "title": {"type": "string"},
                            "content": {"type": "array"},
                        },
                        "required": ["parent_id", "title"],
                    },
                },
                {
                    "name": "query_database",
                    "description": "Query a Notion database",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "database_id": {"type": "string"},
                            "filter": {"type": "object"},
                        },
                        "required": ["database_id"],
                    },
                },
            ]
        }

    def _list_resources(self) -> dict:
        """List available Notion resources.

        Returns:
            Resources list response
        """
        return {
            "resources": [
                {
                    "uri": "notion://databases",
                    "name": "databases",
                    "description": "List of accessible Notion databases",
                    "mimeType": "application/json",
                }
            ]
        }

    async def _get_notion_client(self) -> AsyncClient:
        """Get authenticated Notion client.

        Returns:
            Authenticated Notion client
        """
        if not self.oauth_handler:
            oauth_config = OAuth2Config(
                client_id=self.settings.notion_oauth_client_id,
                client_secret=self.settings.notion_oauth_client_secret,
                token_url=self.settings.notion_token_url,
                scopes=["read", "write"],
            )
            self.oauth_handler = OAuth2Handler(oauth_config)
            await self.oauth_handler.__aenter__()

        token = await self.oauth_handler.get_access_token()
        return AsyncClient(auth=token)

    async def _call_tool(self, tool_name: str, arguments: dict) -> dict:
        """Call a Notion tool.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        logger.info("Calling Notion tool", tool=tool_name, arguments=arguments)

        try:
            notion = await self._get_notion_client()

            if tool_name == "search_pages":
                query = arguments["query"]
                filter_obj = arguments.get("filter")

                search_params = {"query": query}
                if filter_obj:
                    search_params["filter"] = filter_obj

                results = await notion.search(**search_params)
                return {"content": [{"type": "text", "text": str(results)}]}

            elif tool_name == "get_page":
                page_id = arguments["page_id"]
                page = await notion.pages.retrieve(page_id=page_id)
                blocks = await notion.blocks.children.list(block_id=page_id)
                return {
                    "content": [
                        {"type": "text", "text": f"Page: {page}\n\nBlocks: {blocks}"}
                    ]
                }

            elif tool_name == "create_page":
                parent_id = arguments["parent_id"]
                title = arguments["title"]
                content = arguments.get("content", [])

                page_data = {
                    "parent": {"page_id": parent_id},
                    "properties": {
                        "title": [{"text": {"content": title}}]
                    },
                }

                if content:
                    page_data["children"] = content

                page = await notion.pages.create(**page_data)
                return {
                    "content": [
                        {"type": "text", "text": f"Created page: {page['id']}"}
                    ]
                }

            elif tool_name == "query_database":
                database_id = arguments["database_id"]
                filter_obj = arguments.get("filter")

                query_params = {"database_id": database_id}
                if filter_obj:
                    query_params["filter"] = filter_obj

                results = await notion.databases.query(**query_params)
                return {"content": [{"type": "text", "text": str(results)}]}

            else:
                return {"error": f"Unknown tool: {tool_name}"}

        except Exception as e:
            logger.error("Error calling Notion tool", tool=tool_name, error=str(e))
            return {"error": str(e)}

    async def _read_resource(self, uri: str) -> dict:
        """Read a Notion resource.

        Args:
            uri: Resource URI

        Returns:
            Resource data
        """
        try:
            notion = await self._get_notion_client()

            if uri == "notion://databases":
                results = await notion.search(filter={"property": "object", "value": "database"})
                return {
                    "contents": [
                        {
                            "uri": uri,
                            "mimeType": "application/json",
                            "text": str(results),
                        }
                    ]
                }

            else:
                return {"error": f"Unknown resource: {uri}"}

        except Exception as e:
            logger.error("Error reading Notion resource", uri=uri, error=str(e))
            return {"error": str(e)}

    async def cleanup(self) -> None:
        """Cleanup resources."""
        if self.oauth_handler:
            await self.oauth_handler.__aexit__(None, None, None)
        if self.notion_client:
            await self.notion_client.aclose()


def create_app() -> FastAPI:
    """Create and configure the Notion MCP server application.

    Returns:
        Configured FastAPI application
    """
    settings = Settings()
    setup_logging(settings.log_level, settings.json_logs)

    server = NotionMCPServer(settings)
    return server.app


# For running with uvicorn
app = create_app()
