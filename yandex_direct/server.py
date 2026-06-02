"""Yandex.Direct API v5 MCP Server."""

import asyncio
import json
import os
import sys
import logging
from typing import Any, Dict, List, Optional, Union

from mcp.server.models import InitializationOptions
from mcp.server import Server, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource
import structlog
from structlog.processors import JSONRenderer

from .tools import YandexDirectTools

logger = structlog.get_logger(__name__)


class YandexDirectMCPServer:
    """MCP Server for Yandex.Direct API v5 + v4 (Wordstat)."""

    def __init__(self):
        self.server = Server("yandex-direct-mcp")

        use_sandbox = os.environ.get("YANDEX_DIRECT_SANDBOX", "false").lower() in ("true", "1", "yes")
        client_login = os.environ.get("YANDEX_DIRECT_CLIENT_LOGIN", "")

        # Build multi-account registry from environment
        accounts = self._load_accounts()

        # Determine which token to start with
        start_account = os.environ.get("YANDEX_DIRECT_DEFAULT_ACCOUNT", "")
        if start_account and start_account in accounts:
            token = accounts[start_account]["token"]
        else:
            token = os.environ.get("YANDEX_DIRECT_TOKEN", "")

        if not token:
            logger.error("YANDEX_DIRECT_TOKEN not set and no accounts configured")
            raise ValueError("YANDEX_DIRECT_TOKEN environment variable is required")

        self.tools = YandexDirectTools(
            token=token,
            use_sandbox=use_sandbox,
            client_login=client_login or None,
            accounts=accounts,
        )
        self._register_handlers()

    def _load_accounts(self) -> dict:
        """Load Yandex.Direct accounts from YANDEX_DIRECT_ACCOUNTS_* env vars.

        Convention:
          YANDEX_DIRECT_ACCOUNTS=main,client2
          YANDEX_DIRECT_ACCOUNT_MAIN_TOKEN=...
          YANDEX_DIRECT_ACCOUNT_MAIN_DESC=Main account
          YANDEX_DIRECT_ACCOUNT_MAIN_LOGIN=  (optional client_login)

        Falls back to a single 'default' account from YANDEX_DIRECT_TOKEN.
        """
        accounts_str = os.environ.get("YANDEX_DIRECT_ACCOUNTS", "")

        if accounts_str:
            accounts = {}
            for name in accounts_str.split(","):
                name = name.strip()
                prefix = f"YANDEX_DIRECT_ACCOUNT_{name.upper()}"
                token = os.environ.get(f"{prefix}_TOKEN", "")
                if token:
                    accounts[name] = {
                        "token": token,
                        "description": os.environ.get(f"{prefix}_DESC", name),
                        "client_login": os.environ.get(f"{prefix}_LOGIN", ""),
                    }
            return accounts

        # Fallback: a single 'default' account from YANDEX_DIRECT_TOKEN
        accounts = {}
        token = os.environ.get("YANDEX_DIRECT_TOKEN", "")
        if token:
            accounts["default"] = {
                "token": token,
                "description": "Default account",
            }
        return accounts

    def _register_handlers(self) -> None:
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            return self.tools.get_all_tools()

        @self.server.call_tool()
        async def handle_call_tool(
            name: str, arguments: Optional[Dict[str, Any]] = None
        ) -> List[Union[TextContent, ImageContent, EmbeddedResource]]:
            try:
                result = await self.tools.execute_tool(name, arguments or {})
                try:
                    content = json.dumps(result, indent=2, default=str, ensure_ascii=False)
                except (TypeError, ValueError) as e:
                    content = json.dumps(
                        {"success": False, "error": f"Serialization failed: {e}", "tool": name},
                        indent=2,
                    )
                return [TextContent(type="text", text=content)]
            except Exception as e:
                logger.error(f"Tool execution failed: {e}", tool=name)
                error_resp = {"success": False, "error": str(e), "tool": name}
                return [TextContent(type="text", text=json.dumps(error_resp, indent=2, ensure_ascii=False))]

    async def run(self) -> None:
        async with stdio_server() as (read_stream, write_stream):
            init_options = InitializationOptions(
                server_name="yandex-direct-mcp",
                server_version="1.0.0",
                capabilities=self.server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            )
            await self.server.run(read_stream, write_stream, init_options)


def configure_logging():
    """Configure structured JSON logging to stderr."""
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(format="%(message)s", stream=sys.stderr, level=getattr(logging, log_level, logging.INFO))


async def main():
    configure_logging()
    try:
        server = YandexDirectMCPServer()
        logger.info("Yandex.Direct MCP server starting", tools=len(server.tools.get_all_tools()))
        await server.run()
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
        raise
