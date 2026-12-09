# bs"d - lehagdil torah velahadir
"""Redis location and key names, derived from the DEPLOYMENT_SETUP system variable.

All three setups may share one (free-tier) Redis database: every key is prefixed with the
setup name, so railway_prod, streamlit_prod and streamlit_testing never mix. A dedicated
database can be used for one setup by also setting ``REDIS_URL_<SETUP>`` (for example
``REDIS_URL_STREAMLIT_TESTING``), which takes precedence over the shared ``REDIS_URL``.
"""

from __future__ import annotations

import os

from system_common.DeploymentSetup import DeploymentSetup, get_deployment_setup
from system_common.SystemFunctions import get_secret

ACTIONS_CAP = 30
MCP_CALLS_CAP = 100
REDIS_URL_KEY = "REDIS_URL"
KEY_ROOT = "eitz"


def redis_url(setup: DeploymentSetup | None = None) -> str | None:
    setup = setup or get_deployment_setup()
    for key in (f"{REDIS_URL_KEY}_{setup.name}", REDIS_URL_KEY):
        value = os.environ.get(key) or _secret(key)
        if value:
            return value.strip()
    return None


def _secret(key: str) -> str | None:
    try:
        return get_secret(key)
    except Exception:
        return None


def key_prefix(setup: DeploymentSetup | None = None) -> str:
    return f"{KEY_ROOT}:{(setup or get_deployment_setup()).value}"


def actions_key(setup: DeploymentSetup | None = None) -> str:
    return f"{key_prefix(setup)}:actions"


def mcp_calls_key(setup: DeploymentSetup | None = None) -> str:
    return f"{key_prefix(setup)}:mcp_calls"
