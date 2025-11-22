"""Slack MCP Server implementation."""

from typing import Any, Optional
from fastapi import FastAPI, Depends
from fastapi.responses import JSONResponse
from slack_sdk.web.async_client import AsyncWebClient
import structlog

from shared.auth.oauth import OAuth2Handler, OAuth2Config
from shared.auth.bearer import BearerTokenValidator
from shared.utils.config import Settings
from shared.utils.logging import setup_logging

logger = structlog.get_logger()


class SlackMCPServer:
    """MCP Server for Slack integration."""

    def __init__(self, settings: Settings):
        """Initialize Slack MCP server.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.app = FastAPI(title="Slack MCP Server", version="1.0.0")
        self.oauth_handler: Optional[OAuth2Handler] = None
        self.token_validator = BearerTokenValidator(settings.litellm_master_key)
        self.slack_client: Optional[AsyncWebClient] = None

        # Set up routes
        self._setup_routes()

    def _setup_routes(self) -> None:
        """Set up FastAPI routes for MCP protocol."""

        @self.app.get("/health")
        async def health() -> dict:
            """Health check endpoint."""
            return {"status": "healthy", "server": "slack-mcp"}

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
        """List available Slack tools.

        Returns:
            Tools list response
        """
        return {
            "tools": [
                {
                    "name": "list_channels",
                    "description": "List Slack channels",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "types": {
                                "type": "string",
                                "description": "Comma-separated channel types",
                            }
                        },
                    },
                },
                {
                    "name": "send_message",
                    "description": "Send a message to a Slack channel",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "channel": {"type": "string"},
                            "text": {"type": "string"},
                        },
                        "required": ["channel", "text"],
                    },
                },
                {
                    "name": "get_channel_history",
                    "description": "Retrieve message history from a channel",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "channel": {"type": "string"},
                            "limit": {"type": "integer", "default": 100},
                        },
                        "required": ["channel"],
                    },
                },
                {
                    "name": "search_messages",
                    "description": "Search messages across workspace",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                    },
                },
                {
                    "name": "get_user_info",
                    "description": "Get information about a Slack user",
                    "inputSchema": {
                        "type": "object",
                        "properties": {"user_id": {"type": "string"}},
                        "required": ["user_id"],
                    },
                },
            ]
        }

    def _list_resources(self) -> dict:
        """List available Slack resources.

        Returns:
            Resources list response
        """
        return {
            "resources": [
                {
                    "uri": "slack://channels",
                    "name": "channels",
                    "description": "List of accessible Slack channels",
                    "mimeType": "application/json",
                },
                {
                    "uri": "slack://users",
                    "name": "users",
                    "description": "Workspace user directory",
                    "mimeType": "application/json",
                },
            ]
        }

    async def _get_slack_client(self) -> AsyncWebClient:
        """Get authenticated Slack client.

        Returns:
            Authenticated Slack client
        """
        if not self.oauth_handler:
            oauth_config = OAuth2Config(
                client_id=self.settings.slack_oauth_client_id,
                client_secret=self.settings.slack_oauth_client_secret,
                token_url=self.settings.slack_token_url,
                scopes=[
                    "channels:read",
                    "channels:write",
                    "chat:write",
                    "users:read",
                    "search:read",
                ],
            )
            self.oauth_handler = OAuth2Handler(oauth_config)
            await self.oauth_handler.__aenter__()

        token = await self.oauth_handler.get_access_token()
        return AsyncWebClient(token=token)

    async def _call_tool(self, tool_name: str, arguments: dict) -> dict:
        """Call a Slack tool.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            Tool execution result
        """
        logger.info("Calling Slack tool", tool=tool_name, arguments=arguments)

        try:
            slack = await self._get_slack_client()

            if tool_name == "list_channels":
                types = arguments.get("types", "public_channel,private_channel")
                response = await slack.conversations_list(types=types)

                if response["ok"]:
                    channels = [
                        {"id": c["id"], "name": c["name"], "is_private": c.get("is_private", False)}
                        for c in response["channels"]
                    ]
                    return {"content": [{"type": "text", "text": str(channels)}]}
                else:
                    return {"error": response.get("error", "Unknown error")}

            elif tool_name == "send_message":
                channel = arguments["channel"]
                text = arguments["text"]

                response = await slack.chat_postMessage(channel=channel, text=text)

                if response["ok"]:
                    return {
                        "content": [
                            {"type": "text", "text": f"Message sent to {channel}"}
                        ]
                    }
                else:
                    return {"error": response.get("error", "Unknown error")}

            elif tool_name == "get_channel_history":
                channel = arguments["channel"]
                limit = arguments.get("limit", 100)

                response = await slack.conversations_history(
                    channel=channel, limit=limit
                )

                if response["ok"]:
                    messages = [
                        {"user": m.get("user"), "text": m.get("text"), "ts": m.get("ts")}
                        for m in response["messages"]
                    ]
                    return {"content": [{"type": "text", "text": str(messages)}]}
                else:
                    return {"error": response.get("error", "Unknown error")}

            elif tool_name == "search_messages":
                query = arguments["query"]

                response = await slack.search_messages(query=query)

                if response["ok"]:
                    matches = response.get("messages", {}).get("matches", [])
                    results = [
                        {"text": m.get("text"), "channel": m.get("channel", {}).get("name")}
                        for m in matches
                    ]
                    return {"content": [{"type": "text", "text": str(results)}]}
                else:
                    return {"error": response.get("error", "Unknown error")}

            elif tool_name == "get_user_info":
                user_id = arguments["user_id"]

                response = await slack.users_info(user=user_id)

                if response["ok"]:
                    user = response["user"]
                    user_data = {
                        "id": user["id"],
                        "name": user.get("name"),
                        "real_name": user.get("real_name"),
                        "email": user.get("profile", {}).get("email"),
                    }
                    return {"content": [{"type": "text", "text": str(user_data)}]}
                else:
                    return {"error": response.get("error", "Unknown error")}

            else:
                return {"error": f"Unknown tool: {tool_name}"}

        except Exception as e:
            logger.error("Error calling Slack tool", tool=tool_name, error=str(e))
            return {"error": str(e)}

    async def _read_resource(self, uri: str) -> dict:
        """Read a Slack resource.

        Args:
            uri: Resource URI

        Returns:
            Resource data
        """
        try:
            slack = await self._get_slack_client()

            if uri == "slack://channels":
                response = await slack.conversations_list()

                if response["ok"]:
                    channels = [
                        {"id": c["id"], "name": c["name"]} for c in response["channels"]
                    ]
                    return {
                        "contents": [
                            {
                                "uri": uri,
                                "mimeType": "application/json",
                                "text": str(channels),
                            }
                        ]
                    }
                else:
                    return {"error": response.get("error", "Unknown error")}

            elif uri == "slack://users":
                response = await slack.users_list()

                if response["ok"]:
                    users = [
                        {"id": u["id"], "name": u.get("name"), "real_name": u.get("real_name")}
                        for u in response["members"]
                        if not u.get("deleted", False)
                    ]
                    return {
                        "contents": [
                            {
                                "uri": uri,
                                "mimeType": "application/json",
                                "text": str(users),
                            }
                        ]
                    }
                else:
                    return {"error": response.get("error", "Unknown error")}

            else:
                return {"error": f"Unknown resource: {uri}"}

        except Exception as e:
            logger.error("Error reading Slack resource", uri=uri, error=str(e))
            return {"error": str(e)}

    async def cleanup(self) -> None:
        """Cleanup resources."""
        if self.oauth_handler:
            await self.oauth_handler.__aexit__(None, None, None)


def create_app() -> FastAPI:
    """Create and configure the Slack MCP server application.

    Returns:
        Configured FastAPI application
    """
    settings = Settings()
    setup_logging(settings.log_level, settings.json_logs)

    server = SlackMCPServer(settings)
    return server.app


# For running with uvicorn
app = create_app()
