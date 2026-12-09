# bs"d - lehagdil torah velahadir
"""Audit event records stored (as JSON) in Redis."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from typing import Any, ClassVar, Self

MAX_VALUE_LENGTH = 120
MAX_PARAMS = 12


def clip(value: Any, limit: int = MAX_VALUE_LENGTH) -> Any:
    """Keep stored values small: long strings are cut, containers are stringified."""
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[: limit - 1] + "\u2026"


def clip_params(params: dict[str, Any]) -> dict[str, Any]:
    return {str(k)[:40]: clip(v) for k, v in list(params.items())[:MAX_PARAMS]}


class AuditRecord:
    """Base for JSON-serialisable audit records."""

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)  # type: ignore[call-overload]

    @classmethod
    def from_json(cls, raw: str) -> Self:
        data = json.loads(raw)
        known = cls.__dataclass_fields__.keys()  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class ActionEvent(AuditRecord):
    """One user action in the web UI (mirrors what is sent to Google Analytics)."""

    KIND: ClassVar[str] = "action"

    name: str
    session: str
    lang: str = ""
    page: str = ""
    admin: bool = False
    params: dict[str, Any] = field(default_factory=dict)
    ts: float = field(default_factory=time.time)


@dataclass
class McpCallEvent(AuditRecord):
    """One MCP tool call, tagged with the best available caller/session identifier."""

    KIND: ClassVar[str] = "mcp_call"

    tool: str
    outcome: str
    duration_ms: int
    session: str
    session_source: str = ""
    client: str = ""
    user_agent: str = ""
    request_id: str = ""
    admin: bool = False
    args: dict[str, Any] = field(default_factory=dict)
    ts: float = field(default_factory=time.time)
