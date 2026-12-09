"""Community Cloud entrypoint for the research MCP and its information page."""

import asyncio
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
                await PlainTextResponse("MCP is disabled or still starting", status_code=503)(scope, receive, send)
            else:
                await mcp_app(scope, receive, send)
            return
        if scope["type"] == "http" and scope["path"] == "/":
            method = scope["method"]
            accepts_stream = any(
                name.lower() == b"accept" and b"text/event-stream" in value.lower()
                for name, value in scope["headers"]
            )
            if method in {"POST", "DELETE"} or (method == "GET" and accepts_stream):
                if mcp_app is None:
                    await PlainTextResponse("MCP is disabled or still starting", status_code=503)(scope, receive, send)
                else:
                    await mcp_app(scope, receive, send)
                return
        await self.app(scope, receive, send)


mcp_app: ASGIApp | None = None


def _load_mcp():
    _log("loading deployment setup")
    from system_common.DeploymentSetup import get_deployment_setup

    get_deployment_setup()
    os.environ["EITZ_DB_READ_ONLY"] = "true"
    _log("importing research_mcp (heavy imports, DB setup)")
    from research_mcp import mcp

    mcp.settings.streamable_http_path = "/"
    return mcp


async def _run_mcp(stop: asyncio.Event) -> None:
    # Runs in its own task so the page is served while MCP loads, and a failure
    # here is logged instead of keeping the whole app from starting.
    global mcp_app
    try:
        mcp = await asyncio.to_thread(_load_mcp)
        mcp_app = mcp.streamable_http_app()
        async with mcp.session_manager.run():
            _log("MCP ready")
            await stop.wait()
    except Exception:
        _log("MCP STARTUP FAILED\n" + traceback.format_exc())
    finally:
        mcp_app = None


@asynccontextmanager
async def lifespan(_app: App) -> AsyncIterator[None]:
    enabled = os.environ.get("MCP_ENABLED", "true")
    _log(f"lifespan: MCP_ENABLED={enabled}")
    if enabled not in {"true", "false"}:
        raise ValueError("MCP_ENABLED must be true or false.")
    if enabled == "false":
        yield
        return

    stop = asyncio.Event()
    task = asyncio.create_task(_run_mcp(stop))
    try:
        yield
    finally:
        stop.set()
        await task


_log(f"module loaded: python {sys.version.split()[0]}, streamlit {st_version}")
app = App(Path(__file__).with_name("page.py"), middleware=[Middleware(McpRouter)], lifespan=lifespan)
