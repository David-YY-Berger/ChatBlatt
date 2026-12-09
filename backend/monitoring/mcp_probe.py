# bs"d - lehagdil torah velahadir
"""Probe the MCP server's /health endpoint. The MCP being down is a normal, reported state."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

import requests

from system_common.DeploymentSetup import DeploymentSetup, MCP_URLS, get_deployment_setup

HEALTH_PATH = "health"
LOCAL_MCP_PORT = 8502
PROBE_TIMEOUT_SECONDS = 4
HEALTH_URL_KEY = "MCP_HEALTH_URL"


@dataclass
class McpProbe:
    url: str
    up: bool
    latency_ms: float | None = None
    error: str = ""
    health: dict[str, Any] = field(default_factory=dict)


def health_url(setup: DeploymentSetup | None = None) -> str:
    """Railway runs the MCP in the same container; the Streamlit setups use the separate MCP app."""
    override = os.environ.get(HEALTH_URL_KEY)
    if override:
        return override
    setup = setup or get_deployment_setup()
    if setup is DeploymentSetup.RAILWAY_PROD:
        return f"http://127.0.0.1:{LOCAL_MCP_PORT}/{HEALTH_PATH}"
    parts = urlsplit(MCP_URLS[setup])
    return f"{parts.scheme}://{parts.netloc}/{HEALTH_PATH}"


def probe(url: str | None = None) -> McpProbe:
    url = url or health_url()
    started = time.perf_counter()
    try:
        response = requests.get(url, timeout=PROBE_TIMEOUT_SECONDS, headers={"Accept": "application/json"})
        latency = (time.perf_counter() - started) * 1000
        if response.status_code != 200:
            return McpProbe(url, False, latency, f"HTTP {response.status_code}")
        try:
            data = response.json()
        except ValueError:
            return McpProbe(url, False, latency, "Not a health response (app may be asleep)")
        if not isinstance(data, dict) or data.get("status") != "ok":
            return McpProbe(url, False, latency, "Unexpected health payload")
        return McpProbe(url, True, latency, health=data)
    except requests.RequestException as exc:
        return McpProbe(url, False, None, type(exc).__name__)
