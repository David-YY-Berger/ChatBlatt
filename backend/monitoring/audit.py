# bs"d - lehagdil torah velahadir
"""Audit logs for UI actions and MCP calls. Writing never blocks or breaks the caller."""

from __future__ import annotations

import logging
import queue
import threading
from typing import Callable, Generic, TypeVar

from backend.monitoring import config
from backend.monitoring.models import ActionEvent, AuditRecord, McpCallEvent
from backend.monitoring.store import CappedListStore, RedisCappedListStore, RedisConnection, get_connection

log = logging.getLogger(__name__)
T = TypeVar("T", bound=AuditRecord)


class BackgroundWriter:
    """One daemon thread that runs queued write jobs, so Redis latency never reaches a request."""

    def __init__(self, max_pending: int = 512) -> None:
        self._queue: queue.Queue[Callable[[], None]] = queue.Queue(maxsize=max_pending)
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def submit(self, job: Callable[[], None]) -> bool:
        with self._lock:
            if self._thread is None:
                self._thread = threading.Thread(target=self._run, name="monitoring-writer", daemon=True)
                self._thread.start()
        try:
            self._queue.put_nowait(job)
            return True
        except queue.Full:
            log.warning("Monitoring write queue is full; an audit event was dropped.")
            return False

    def flush(self) -> None:
        self._queue.join()

    def _run(self) -> None:
        while True:
            job = self._queue.get()
            try:
                job()
            except Exception as exc:
                log.warning("Monitoring write failed (%s).", type(exc).__name__)
            finally:
                self._queue.task_done()


writer = BackgroundWriter()


class AuditLog(Generic[T]):
    """A capped, newest-first log of one record type backed by a CappedListStore."""

    def __init__(self, record_type: type[T], connection: RedisConnection, key: str, cap: int) -> None:
        self._type = record_type
        self._connection = connection
        self._key = key
        self._cap = cap

    @property
    def cap(self) -> int:
        return self._cap

    def _store(self) -> CappedListStore | None:
        if not self._key.startswith(f"{config.key_prefix()}:"):
            raise RuntimeError("Monitoring key is outside the active deployment namespace.")
        client = self._connection.client()
        return RedisCappedListStore(client, self._key, self._cap) if client is not None else None

    def record(self, event: T) -> None:
        """Queue the event for writing; silently does nothing when Redis is not configured."""
        if not self._connection.configured:
            return
        raw = event.to_json()

        def write() -> None:
            store = self._store()
            if store is None:
                return
            try:
                store.push(raw)
                self._connection.clear_warning()
            except Exception as exc:
                self._connection.warn_once(exc)

        writer.submit(write)

    def recent(self, limit: int | None = None) -> list[T]:
        """Newest-first events; raises if Redis is configured but unreachable."""
        store = self._store()
        if store is None:
            return []
        events: list[T] = []
        for raw in store.recent(limit or self._cap):
            try:
                events.append(self._type.from_json(raw))
            except (ValueError, TypeError):
                continue
        return events


def get_action_log() -> AuditLog[ActionEvent]:
    return AuditLog(ActionEvent, get_connection(), config.actions_key(), config.ACTIONS_CAP)


def get_mcp_call_log() -> AuditLog[McpCallEvent]:
    return AuditLog(McpCallEvent, get_connection(), config.mcp_calls_key(), config.MCP_CALLS_CAP)
