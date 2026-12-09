"""Community Cloud entrypoint for the research MCP and its information page."""

import os
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from starlette.middleware import Middleware
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send
from streamlit.starlette import App

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class McpRouter:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"] == "/health":
            if mcp_app is None:
                await PlainTextResponse("MCP is disabled", status_code=503)(scope, receive, send)
            else:
                await mcp_app(scope, receive, send)
            return
        if scope["type"] == "http" and scope["path"] == "/":
            method = scope["method"]
            accepts_html = any(
                name.lower() == b"accept" and b"text/html" in value.lower()
                for name, value in scope["headers"]
            )
            if method in {"POST", "DELETE"} or (method == "GET" and not accepts_html):
                if mcp_app is None:
                    await PlainTextResponse("MCP is disabled", status_code=503)(scope, receive, send)
                else:
                    await mcp_app(scope, receive, send)
                return
        await self.app(scope, receive, send)


mcp_app: ASGIApp | None = None


@asynccontextmanager
async def lifespan(_app: App) -> AsyncIterator[None]:
    global mcp_app
    from system_common.DeploymentSetup import get_deployment_setup

    get_deployment_setup()
    enabled = os.environ.get("MCP_ENABLED", "true")
    if enabled not in {"true", "false"}:
        raise ValueError("MCP_ENABLED must be true or false.")
    if enabled == "false":
        yield
        return

    os.environ["EITZ_DB_READ_ONLY"] = "true"
    from research_mcp import mcp

    mcp.settings.streamable_http_path = "/"
    mcp_app = mcp.streamable_http_app()
    try:
        async with mcp.session_manager.run():
            yield
    finally:
        mcp_app = None


app = App(Path(__file__).with_name("page.py"), middleware=[Middleware(McpRouter)], lifespan=lifespan)
