# bs"d - lehagdil torah velahadir
"""Capped-list storage interface and its Redis implementation.

Newest entries come first; once a list exceeds its cap the oldest entries are discarded in
the same atomic transaction as the insert.
"""

from __future__ import annotations

import logging
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import requests

from backend.monitoring import config

log = logging.getLogger(__name__)
SOCKET_TIMEOUT_SECONDS = 2


class UpstashRestPipeline:
    def __init__(self, client: "UpstashRestClient", transaction: bool) -> None:
        self._client = client
        self._transaction = transaction
        self._commands: list[list[str | int]] = []

    def __enter__(self) -> "UpstashRestPipeline":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False

    def lpush(self, key: str, value: str) -> None:
        self._commands.append(["LPUSH", key, value])

    def ltrim(self, key: str, start: int, stop: int) -> None:
        self._commands.append(["LTRIM", key, start, stop])

    def execute(self) -> list[Any]:
        return self._client.execute_many(self._commands, self._transaction)


class UpstashRestClient:
    """Small Redis-compatible client for Upstash's HTTPS REST API."""

    def __init__(self, url: str, token: str) -> None:
        self._url = url
        self._headers = {"Authorization": f"Bearer {token}"}

    def _post(self, endpoint: str, body: list[Any]) -> Any:
        response = requests.post(
            endpoint,
            json=body,
            headers=self._headers,
            timeout=SOCKET_TIMEOUT_SECONDS,
            allow_redirects=False,
        )
        response.raise_for_status()
        return response.json()

    @staticmethod
    def _result(payload: Any) -> Any:
        if isinstance(payload, dict):
            if "error" in payload:
                raise RuntimeError("Upstash Redis command failed.")
            if "result" in payload:
                return payload["result"]
        raise RuntimeError("Unexpected response from Upstash Redis.")

    def execute(self, *command: str | int) -> Any:
        return self._result(self._post(self._url, list(command)))

    def execute_many(self, commands: list[list[str | int]], transaction: bool) -> list[Any]:
        endpoint = f"{self._url}/{'multi-exec' if transaction else 'pipeline'}"
        payload = self._post(endpoint, commands)
        if isinstance(payload, dict):
            self._result(payload)
        if not isinstance(payload, list) or len(payload) != len(commands):
            raise RuntimeError("Unexpected response from Upstash Redis transaction.")
        return [self._result(result) for result in payload]

    def ping(self) -> Any:
        return self.execute("PING")

    def info(self, section: str) -> dict[str, str]:
        result = self.execute("INFO", section)
        if not isinstance(result, str):
            return {}
        return dict(
            line.split(":", 1)
            for line in result.splitlines()
            if ":" in line
        )

    def lrange(self, key: str, start: int, stop: int) -> list[str]:
        result = self.execute("LRANGE", key, start, stop)
        return list(result) if isinstance(result, list) else []

    def llen(self, key: str) -> int:
        return int(self.execute("LLEN", key))

    def pipeline(self, transaction: bool = True) -> UpstashRestPipeline:
        return UpstashRestPipeline(self, transaction)


class CappedListStore(ABC):
    @abstractmethod
    def push(self, raw: str) -> None: ...

    @abstractmethod
    def recent(self, limit: int) -> list[str]: ...

    @abstractmethod
    def size(self) -> int: ...


class RedisCappedListStore(CappedListStore):
    def __init__(self, client: Any, key: str, cap: int) -> None:
        self._client = client
        self._key = key
        self._cap = cap

    def push(self, raw: str) -> None:
        with self._client.pipeline(transaction=True) as pipe:
            pipe.lpush(self._key, raw)
            pipe.ltrim(self._key, 0, self._cap - 1)
            pipe.execute()

    def recent(self, limit: int) -> list[str]:
        return list(self._client.lrange(self._key, 0, min(limit, self._cap) - 1))

    def size(self) -> int:
        return int(self._client.llen(self._key))


@dataclass(frozen=True)
class RedisStatus:
    state: str  # "connected" | "not_configured" | "unreachable"
    detail: str = ""
    latency_ms: float | None = None
    used_memory: str = ""
    key_prefix: str = ""


class RedisConnection:
    """Lazily creates one Redis client for the current deployment setup."""

    def __init__(self, redis_config: config.RedisConfig) -> None:
        self._config = redis_config
        self._client: Any = None
        self._lock = threading.Lock()
        self._warned = False

    @property
    def configured(self) -> bool:
        return self._config.configured

    def client(self) -> Any | None:
        if not self.configured:
            return None
        with self._lock:
            if self._client is None:
                if self._config.rest_url and self._config.rest_token:
                    self._client = UpstashRestClient(self._config.rest_url, self._config.rest_token)
                else:
                    import redis

                    self._client = redis.Redis.from_url(
                        self._config.redis_url,
                        decode_responses=True,
                        socket_timeout=SOCKET_TIMEOUT_SECONDS,
                        socket_connect_timeout=SOCKET_TIMEOUT_SECONDS,
                        health_check_interval=30,
                    )
            return self._client

    def warn_once(self, exc: Exception) -> None:
        if not self._warned:
            self._warned = True
            log.warning("Redis monitoring store unavailable (%s).", type(exc).__name__)

    def clear_warning(self) -> None:
        self._warned = False

    def status(self) -> RedisStatus:
        prefix = config.key_prefix()
        if self._config.error:
            return RedisStatus("unreachable", self._config.error, key_prefix=prefix)
        client = self.client()
        if client is None:
            return RedisStatus(
                "not_configured",
                f"Set {config.UPSTASH_URL_KEY} and {config.UPSTASH_TOKEN_KEY} "
                f"(or {config.REDIS_URL_KEY}) to enable the audit logs.",
                key_prefix=prefix,
            )
        try:
            started = time.perf_counter()
            client.ping()
            latency = (time.perf_counter() - started) * 1000
        except Exception as exc:
            return RedisStatus("unreachable", type(exc).__name__, key_prefix=prefix)
        used = ""
        try:
            used = str(client.info("memory").get("used_memory_human", ""))
        except Exception:
            pass
        return RedisStatus("connected", latency_ms=latency, used_memory=used, key_prefix=prefix)


_connections: dict[config.RedisConfig, RedisConnection] = {}
_connections_lock = threading.Lock()


def get_connection() -> RedisConnection:
    redis_config = config.redis_config()
    with _connections_lock:
        if redis_config not in _connections:
            _connections[redis_config] = RedisConnection(redis_config)
        return _connections[redis_config]
