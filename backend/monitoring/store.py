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

from backend.monitoring import config

log = logging.getLogger(__name__)
SOCKET_TIMEOUT_SECONDS = 2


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

    def __init__(self, url: str | None) -> None:
        self._url = url
        self._client: Any = None
        self._lock = threading.Lock()
        self._warned = False

    @property
    def configured(self) -> bool:
        return bool(self._url)

    def client(self) -> Any | None:
        if not self._url:
            return None
        with self._lock:
            if self._client is None:
                import redis

                self._client = redis.Redis.from_url(
                    self._url,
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
        client = self.client()
        if client is None:
            return RedisStatus("not_configured", "Set REDIS_URL to enable the audit logs.", key_prefix=prefix)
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


_connections: dict[str | None, RedisConnection] = {}
_connections_lock = threading.Lock()


def get_connection() -> RedisConnection:
    url = config.redis_url()
    with _connections_lock:
        if url not in _connections:
            _connections[url] = RedisConnection(url)
        return _connections[url]
