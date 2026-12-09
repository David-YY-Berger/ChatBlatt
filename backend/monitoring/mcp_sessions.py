# bs"d - lehagdil torah velahadir
"""Caller/session identification for MCP calls and grouping of calls into AI sessions.

The MCP runs stateless, so there is no protocol session to rely on. The session id is, in order
of preference: the ``Mcp-Session-Id`` header (if a client sends one), otherwise a short hash of
client address + User-Agent. Raw addresses are never stored. Calls from the same caller are
split into separate sessions after a long idle gap.
"""

from __future__ import annotations

import hashlib
from contextvars import ContextVar
from dataclasses import dataclass, field

from backend.monitoring.models import McpCallEvent

SESSION_IDLE_GAP_SECONDS = 30 * 60


@dataclass(frozen=True)
class McpCaller:
    session: str = "unknown"
    session_source: str = "none"
    client: str = ""
    user_agent: str = ""
    request_id: str = ""


CURRENT_CALLER: ContextVar[McpCaller] = ContextVar("mcp_caller", default=McpCaller())


def _short_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:10]


def identify_caller(headers: dict[str, str], peer: str) -> McpCaller:
    """`headers` must have lower-case names. X-Forwarded-For wins over the proxy's address."""
    forwarded = headers.get("x-forwarded-for", "").split(",")[0].strip()
    address = forwarded or peer
    user_agent = headers.get("user-agent", "")[:120]
    client = _short_hash(address) if address else ""
    request_id = headers.get("x-request-id", "")[:64]
    protocol_session = headers.get("mcp-session-id", "")
    if protocol_session:
        return McpCaller(_short_hash(protocol_session), "mcp-session-id", client, user_agent, request_id)
    if address or user_agent:
        return McpCaller(_short_hash(f"{address}|{user_agent}"), "ip+user-agent", client, user_agent, request_id)
    return McpCaller(request_id=request_id)


@dataclass
class McpSession:
    session: str
    source: str
    client: str
    user_agent: str
    calls: list[McpCallEvent] = field(default_factory=list)  # newest first

    @property
    def started(self) -> float:
        return self.calls[-1].ts

    @property
    def last_seen(self) -> float:
        return self.calls[0].ts

    @property
    def failures(self) -> int:
        return sum(1 for c in self.calls if c.outcome != "success")


def group_sessions(calls: list[McpCallEvent]) -> list[McpSession]:
    """Group newest-first calls into sessions, newest session first."""
    open_sessions: dict[str, McpSession] = {}
    sessions: list[McpSession] = []
    for call in calls:
        current = open_sessions.get(call.session)
        if current is None or current.started - call.ts > SESSION_IDLE_GAP_SECONDS:
            current = McpSession(call.session, call.session_source, call.client, call.user_agent)
            open_sessions[call.session] = current
            sessions.append(current)
        current.calls.append(call)
    return sorted(sessions, key=lambda s: s.last_seen, reverse=True)
