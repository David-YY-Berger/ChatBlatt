# bs"d - lehagdil torah velahadir
"""HTML builders for the /system_monitor dashboard. All dynamic text is escaped."""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from typing import Any

from backend.monitoring.dashboard import DashboardData
from backend.monitoring.mcp_probe import McpProbe
from backend.monitoring.mcp_sessions import McpSession
from backend.monitoring.models import ActionEvent, McpCallEvent
from backend.monitoring.store import RedisStatus
from backend.monitoring.system_stats import SystemSnapshot

_ACTION_COLORS = {
    "page_view": "#60a5fa",
    "app_search": "#a78bfa",
}
_PALETTE = ["#22d3ee", "#34d399", "#fbbf24", "#f472b6", "#fb923c", "#a3e635", "#c084fc"]


def human_bytes(value: float | None) -> str:
    if value is None:
        return "-"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(value) < 1024 or unit == "TB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return "-"


def human_duration(seconds: float) -> str:
    seconds = int(seconds)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, secs = divmod(rest, 60)
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    if minutes:
        return f"{minutes}m {secs}s"
    return f"{secs}s"


def ago(ts: float, now: float) -> str:
    return f"{human_duration(max(0, now - ts))} ago"


def clock(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%H:%M:%S")


def stamp(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _level(percent: float) -> str:
    return "ok" if percent < 60 else "warn" if percent < 85 else "bad"


def _gauge(label: str, percent: float, caption: str) -> str:
    percent = max(0.0, min(100.0, percent))
    return (
        f'<div class="sm-gauge sm-{_level(percent)}">'
        f'<div class="sm-ring" style="--p:{percent:.1f}">'
        f'<div class="sm-gauge-value">{percent:.0f}<span>%</span></div></div>'
        f'<div class="sm-gauge-label">{escape(label)}</div>'
        f'<div class="sm-gauge-caption">{escape(caption)}</div></div>'
    )


def _fact(label: str, value: Any) -> str:
    return f'<div class="sm-fact"><span>{escape(label)}</span><b>{escape(str(value))}</b></div>'


def _pill(text: str, level: str) -> str:
    return f'<span class="sm-pill sm-{level}"><i></i>{escape(text)}</span>'


def _snapshot_card(title: str, snap: SystemSnapshot, extra_facts: list[tuple[str, Any]]) -> str:
    memory_percent, memory_caption = snap.memory_percent, f"{human_bytes(snap.memory_used)} / {human_bytes(snap.memory_total)}"
    if snap.container_memory_limit and snap.container_memory_used is not None:
        memory_percent = snap.container_memory_used / snap.container_memory_limit * 100
        memory_caption = (f"{human_bytes(snap.container_memory_used)} / "
                          f"{human_bytes(snap.container_memory_limit)} (container)")
    facts = [
        ("Process memory", human_bytes(snap.process_rss)),
        ("Process CPU", f"{snap.process_cpu_percent:.1f}%"),
        ("CPU cores", snap.cpu_cores),
        ("Threads", snap.threads),
        ("Uptime", human_duration(snap.uptime_seconds)),
        ("Swap", f"{snap.swap_percent:.0f}%"),
        ("Load avg", " / ".join(map(str, snap.load_avg)) or "n/a"),
        ("Python", snap.python),
        ("Host", snap.hostname),
        *extra_facts,
    ]
    return (
        f'<section class="sm-card"><h3>{escape(title)}</h3><div class="sm-gauges">'
        f'{_gauge("CPU", snap.cpu_percent, f"{snap.cpu_cores} cores")}'
        f'{_gauge("Memory", memory_percent, memory_caption)}'
        f'{_gauge("Disk", snap.disk_percent, f"{human_bytes(snap.disk_used)} / {human_bytes(snap.disk_total)}")}'
        f'</div><div class="sm-facts">{"".join(_fact(k, v) for k, v in facts)}</div></section>'
    )


def _mcp_card(probe: McpProbe) -> str:
    if not probe.up:
        return (
            '<section class="sm-card sm-offline"><h3>MCP server</h3>'
            '<div class="sm-down"><div class="sm-down-icon">&#9211;</div><b>MCP server is offline</b>'
            f'<p>{escape(probe.error or "No response")}</p>'
            f'<code>{escape(probe.url)}</code>'
            "<p class=\"sm-muted\">This is expected when the MCP is stopped or asleep. "
            "It will turn green automatically when it responds.</p></div></section>"
        )
    health = probe.health
    snap = SystemSnapshot(**{k: v for k, v in health.items() if k in SystemSnapshot.__dataclass_fields__})
    extra = snap.extra
    facts = [("Response time", f"{probe.latency_ms:.0f} ms" if probe.latency_ms is not None else "-"),
             ("Tools exposed", extra.get("tools", "-")),
             ("Calls since start", extra.get("calls_since_start", "-"))]
    return _snapshot_card("MCP server", snap, facts)


def _redis_pill(status: RedisStatus) -> str:
    if status.state == "connected":
        return _pill(f"Redis {status.latency_ms:.0f} ms", "ok")
    if status.state == "not_configured":
        return _pill("Redis not configured", "warn")
    return _pill("Redis unreachable", "bad")


def header_html(data: DashboardData) -> str:
    mcp_pill = _pill("MCP online", "ok") if data.mcp.up else _pill("MCP offline", "bad")
    return (
        '<header class="sm-hero"><div><div class="sm-eyebrow">Eitz Habina</div>'
        '<h1>System Monitor</h1></div><div class="sm-pills">'
        f'<span class="sm-setup">{escape(data.setup)}</span>'
        f'{_pill("Web online", "ok")}{mcp_pill}{_redis_pill(data.redis)}'
        f'</div></header>'
    )


def servers_html(data: DashboardData) -> str:
    web_facts = [("Platform", data.app.platform)]
    redis = data.redis
    cards = [_snapshot_card("Web app server", data.app, web_facts), _mcp_card(data.mcp)]
    redis_facts = [
        ("State", redis.state.replace("_", " ")),
        ("Key prefix", redis.key_prefix),
        ("Latency", f"{redis.latency_ms:.0f} ms" if redis.latency_ms is not None else "-"),
        ("Memory used", redis.used_memory or "-"),
        ("Action rows", f"{len(data.actions)} / {data.actions_cap}"),
        ("MCP call rows", f"{len(data.mcp_calls)} / {data.mcp_calls_cap}"),
    ]
    note = f"<p class=\"sm-muted\">{escape(redis.detail)}</p>" if redis.detail else ""
    cards.append(
        '<section class="sm-card"><h3>Redis audit store</h3>'
        f'<div class="sm-facts sm-facts-wide">{"".join(_fact(k, v) for k, v in redis_facts)}</div>{note}</section>'
    )
    return f'<div class="sm-grid">{"".join(cards)}</div>'


def _color(name: str) -> str:
    return _ACTION_COLORS.get(name) or _PALETTE[sum(map(ord, name)) % len(_PALETTE)]


def _kv(items: dict[str, Any]) -> str:
    if not items:
        return '<span class="sm-muted">No additional details.</span>'
    return "".join(
        f'<div class="sm-kv"><span>{escape(str(k))}</span><code>{escape(str(v))}</code></div>'
        for k, v in items.items()
    )


def _preview(params: dict[str, Any]) -> str:
    """The most informative value to show in a collapsed row: the first non-empty text."""
    for value in params.values():
        if isinstance(value, str) and value:
            return value
    return ""


def _action_row(event: ActionEvent, now: float) -> str:
    color = _color(event.name)
    admin = '<em class="sm-tag">admin</em>' if event.admin else ""
    details = {
        "time": stamp(event.ts), "session": event.session, "language": event.lang,
        "page": event.page or "/", **event.params,
    }
    return (
        f'<details class="sm-row"><summary>'
        f'<span class="sm-time" title="{escape(stamp(event.ts))}">{clock(event.ts)}'
        f'<small>{escape(ago(event.ts, now))}</small></span>'
        f'<span class="sm-chip" style="--c:{color}">{escape(event.name)}</span>'
        f'<span class="sm-cell">{escape(event.page or "/")}</span>'
        f'<span class="sm-cell sm-lang">{escape(event.lang)}</span>'
        f'<span class="sm-cell sm-preview">{escape(_preview(event.params))}</span>'
        f'<span class="sm-cell sm-sess">{escape(event.session)}{admin}</span>'
        f'</summary><div class="sm-detail">{_kv(details)}</div></details>'
    )


def actions_html(data: DashboardData) -> str:
    title = (f'<div class="sm-section"><h2>User actions</h2>'
             f'<span class="sm-count">last {len(data.actions)} of {data.actions_cap}</span></div>')
    if data.redis.state != "connected":
        return title + '<div class="sm-empty">Audit log unavailable until Redis is connected.</div>'
    if data.log_error:
        return title + f'<div class="sm-empty">Could not read the audit log ({escape(data.log_error)}).</div>'
    if not data.actions:
        return title + '<div class="sm-empty">No actions recorded yet.</div>'
    head = ('<div class="sm-head"><span>Time</span><span>Action</span><span>Page</span>'
            '<span>Lang</span><span>Detail</span><span>Session</span></div>')
    rows = "".join(_action_row(e, data.fetched_at) for e in data.actions)
    return f'{title}<div class="sm-table">{head}{rows}</div>'


def _call_row(call: McpCallEvent, now: float) -> str:
    level = "ok" if call.outcome == "success" else "bad"
    admin = '<em class="sm-tag">admin</em>' if call.admin else ""
    details = {"time": stamp(call.ts), "request id": call.request_id or "-", **call.args}
    return (
        f'<details class="sm-row sm-call"><summary>'
        f'<span class="sm-time">{clock(call.ts)}<small>{escape(ago(call.ts, now))}</small></span>'
        f'<span class="sm-chip" style="--c:{_color(call.tool)}">{escape(call.tool)}</span>'
        f'<span class="sm-cell sm-preview">{escape(_preview(call.args))}</span>'
        f'<span class="sm-cell">{call.duration_ms} ms</span>'
        f'<span class="sm-cell"><span class="sm-dot sm-{level}"></span>{escape(call.outcome)}{admin}</span>'
        f'</summary><div class="sm-detail">{_kv(details)}</div></details>'
    )


def _session_block(session: McpSession, now: float) -> str:
    total = sum(c.duration_ms for c in session.calls)
    failures = (f'<span class="sm-chip sm-chip-bad">{session.failures} failed</span>'
                if session.failures else "")
    agent = session.user_agent or "unknown client"
    return (
        '<details class="sm-session"><summary>'
        f'<span class="sm-sid">{escape(session.session)}</span>'
        f'<span class="sm-agent" title="{escape(agent)}">{escape(agent)}</span>'
        f'<span class="sm-chip" style="--c:#22d3ee">{len(session.calls)} calls</span>{failures}'
        f'<span class="sm-cell">avg {total // len(session.calls)} ms</span>'
        f'<span class="sm-time">{clock(session.last_seen)}<small>{escape(ago(session.last_seen, now))}</small></span>'
        '</summary><div class="sm-calls">'
        f'<div class="sm-session-meta">grouped by <b>{escape(session.source)}</b> · '
        f'started {escape(stamp(session.started))}</div>'
        + "".join(_call_row(c, now) for c in session.calls)
        + "</div></details>"
    )


def mcp_calls_title(data: DashboardData, sessions: int) -> str:
    return (f'<div class="sm-section"><h2>MCP calls</h2><span class="sm-count">'
            f'{len(data.mcp_calls)} of last {data.mcp_calls_cap} calls · {sessions} AI sessions</span></div>')


def mcp_sessions_html(data: DashboardData, sessions: list[McpSession]) -> str:
    if data.redis.state != "connected":
        return '<div class="sm-empty">MCP audit log unavailable until Redis is connected.</div>'
    if not sessions:
        return '<div class="sm-empty">No MCP calls recorded yet.</div>'
    return "".join(_session_block(s, data.fetched_at) for s in sessions)
