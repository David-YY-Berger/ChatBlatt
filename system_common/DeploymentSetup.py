# bs"d - lehagdil torah velahadir
"""Deployment setups and the public URLs derived from the DEPLOYMENT_SETUP system variable."""

from __future__ import annotations

import os
from enum import Enum
from urllib.parse import urlsplit

DEPLOYMENT_SETUP_KEY = "DEPLOYMENT_SETUP"


class DeploymentSetup(str, Enum):
    STREAMLIT_PROD = "streamlit_prod"
    STREAMLIT_TESTING = "streamlit_testing"
    RAILWAY_PROD = "railway_prod"


DEPLOYMENT_URLS: dict[DeploymentSetup, str] = {
    DeploymentSetup.STREAMLIT_PROD: "https://eitz-habina.streamlit.app/",
    DeploymentSetup.STREAMLIT_TESTING: "https://eitz-habina-testing.streamlit.app/",
    DeploymentSetup.RAILWAY_PROD: "https://eitz-habina-prod.up.railway.app/",
}
MCP_URLS: dict[DeploymentSetup, str] = {
    DeploymentSetup.STREAMLIT_PROD: "https://eitz-habina-mcp.streamlit.app/",
    DeploymentSetup.STREAMLIT_TESTING: "https://eitz-habina-mcp-testing.streamlit.app/",
    DeploymentSetup.RAILWAY_PROD: "https://eitz-habina-prod.up.railway.app/mcp",
}


def parse_deployment_setup(value: str | None) -> DeploymentSetup:
    try:
        return DeploymentSetup((value or "").strip())
    except ValueError:
        options = ", ".join(s.value for s in DeploymentSetup)
        raise ValueError(f"{DEPLOYMENT_SETUP_KEY} must be one of: {options}.") from None


def get_deployment_setup() -> DeploymentSetup:
    """Read DEPLOYMENT_SETUP from the environment, falling back to Streamlit secrets."""
    value = os.environ.get(DEPLOYMENT_SETUP_KEY)
    if value is None:
        from system_common.SystemFunctions import get_secret
        try:
            value = get_secret(DEPLOYMENT_SETUP_KEY)
        except Exception:
            value = None
    return parse_deployment_setup(value)


def get_deployment_url() -> str:
    return DEPLOYMENT_URLS[get_deployment_setup()]


def get_mcp_url() -> str:
    return MCP_URLS[get_deployment_setup()]


def get_mcp_hostname() -> str:
    return urlsplit(get_mcp_url()).hostname or ""


def is_testing_setup() -> bool:
    return get_deployment_setup() is DeploymentSetup.STREAMLIT_TESTING
