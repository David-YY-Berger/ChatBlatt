# bs"d - lehagdil torah velahadir
"""Redis credentials and key names, derived from DEPLOYMENT_SETUP."""

from __future__ import annotations

import os
from dataclasses import dataclass

from system_common.DeploymentSetup import DeploymentSetup, get_deployment_setup
from system_common.SystemFunctions import get_secret

ACTIONS_CAP = 30
MCP_CALLS_CAP = 100
REDIS_URL_KEY = "REDIS_URL"
UPSTASH_URL_KEY = "UPSTASH_REDIS_REST_URL"
UPSTASH_TOKEN_KEY = "UPSTASH_REDIS_REST_TOKEN"
KEY_ROOT = "eitz"


@dataclass(frozen=True)
class RedisConfig:
    redis_url: str | None = None
    rest_url: str | None = None
    rest_token: str | None = None
    error: str = ""

    @property
    def configured(self) -> bool:
        return bool(self.redis_url or (self.rest_url and self.rest_token))


def redis_config(setup: DeploymentSetup | None = None) -> RedisConfig:
    setup = setup or get_deployment_setup()
    scoped_suffix = f"_{setup.name}"
    for suffix in (scoped_suffix, ""):
        rest_url = _setting(f"{UPSTASH_URL_KEY}{suffix}")
        rest_token = _setting(f"{UPSTASH_TOKEN_KEY}{suffix}")
        if rest_url or rest_token:
            if not rest_url or not rest_token:
                return RedisConfig(error=(
                    f"Set both {UPSTASH_URL_KEY}{suffix} and "
                    f"{UPSTASH_TOKEN_KEY}{suffix} for this deployment."
                ))
            return RedisConfig(rest_url=rest_url.rstrip("/"), rest_token=rest_token)

        url = _setting(f"{REDIS_URL_KEY}{suffix}")
        if url:
            return RedisConfig(redis_url=url)
    return RedisConfig()


def redis_url(setup: DeploymentSetup | None = None) -> str | None:
    """Compatibility helper for callers that only use the Redis-protocol URL."""
    return redis_config(setup).redis_url


def _setting(key: str) -> str | None:
    value = os.environ.get(key) or _secret(key)
    return value.strip() if value else None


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
