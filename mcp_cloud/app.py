"""Community Cloud entrypoint for the research MCP and its information page."""

import os
import sys
import time
import traceback
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from starlette.middleware import Middleware
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send
from streamlit import __version__ as st_version
from streamlit.starlette import App

_START = time.monotonic()


def _log(message: str) -> None:
    print(f"[mcp_cloud +{time.monotonic() - _START:.1f}s] {message}", file=sys.stderr, flush=True)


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
    try:
        _log("lifespan: loading deployment setup")
        from system_common.DeploymentSetup import get_deployment_setup

        get_deployment_setup()
        enabled = os.environ.get("MCP_ENABLED", "true")
        _log(f"lifespan: MCP_ENABLED={enabled}")
        if enabled not in {"true", "false"}:
            raise ValueError("MCP_ENABLED must be true or false.")
        if enabled == "false":
            yield
            return

        os.environ["EITZ_DB_READ_ONLY"] = "true"
        _log("lifespan: importing research_mcp (heavy imports, DB setup)")
        from research_mcp import mcp

        _log("lifespan: research_mcp imported, building MCP app")
        mcp.settings.streamable_http_path = "/"
        mcp_app = mcp.streamable_http_app()
    except BaseException:
        _log("lifespan: STARTUP FAILED\n" + traceback.format_exc())
        raise
    try:
        async with mcp.session_manager.run():
            _log("lifespan: startup complete")
            yield
    finally:
        mcp_app = None


_log(f"module loaded: python {sys.version.split()[0]}, streamlit {st_version}")
app = App(Path(__file__).with_name("page.py"), middleware=[Middleware(McpRouter)], lifespan=lifespan)
