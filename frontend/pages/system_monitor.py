# bs"d - lehagdil torah velahadir
"""/system_monitor: live health of the web app, the MCP server and the Redis audit logs.

Manual mode (default) refreshes on "Ping now". Auto mode re-runs a Streamlit fragment every
10 seconds; the fragment timer lives in the browser session, so it stops as soon as the tab is closed.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from backend.monitoring.dashboard import DashboardData, collect_dashboard
from backend.monitoring.mcp_sessions import group_sessions
from pages import system_monitor_view as view

AUTO_PING_SECONDS = 10
SESSIONS_PER_PAGE = 6
_DATA = "_monitor_data"
_PAGE = "_monitor_session_page"
def _css() -> str:
    return (Path(__file__).resolve().parent.parent / "assets" / "system_monitor.css").read_text(encoding="utf-8")


def _refresh() -> None:
    st.session_state[_DATA] = collect_dashboard()


def _change_page(delta: int) -> None:
    st.session_state[_PAGE] = max(0, st.session_state.get(_PAGE, 0) + delta)


def _render_body(auto: bool) -> None:
    if auto:
        _refresh()
    data: DashboardData = st.session_state[_DATA]
    st.html(view.header_html(data) + view.servers_html(data))
    st.html(view.actions_html(data))

    sessions = group_sessions(data.mcp_calls)
    pages = max(1, -(-len(sessions) // SESSIONS_PER_PAGE))
    current = min(st.session_state.get(_PAGE, 0), pages - 1)
    st.session_state[_PAGE] = current
    start = current * SESSIONS_PER_PAGE
    st.html(view.mcp_calls_title(data, len(sessions))
            + view.mcp_sessions_html(data, sessions[start:start + SESSIONS_PER_PAGE]))
    if pages > 1:
        prev_col, label_col, next_col, _ = st.columns([1, 1.4, 1, 6])
        prev_col.button("\u25c0 Newer", key="sm_prev", disabled=current == 0,
                        on_click=_change_page, args=(-1,), use_container_width=True)
        label_col.markdown(f"<div class='sm-foot' style='text-align:center'>Page {current + 1} / {pages}</div>",
                           unsafe_allow_html=True)
        next_col.button("Older \u25b6", key="sm_next", disabled=current >= pages - 1,
                        on_click=_change_page, args=(1,), use_container_width=True)
    updated = datetime.fromtimestamp(data.fetched_at, tz=timezone.utc).strftime("%H:%M:%S UTC")
    mode = f"auto every {AUTO_PING_SECONDS}s" if auto else "manual"
    st.html(f'<div class="sm-foot">Last ping {updated} · {mode}</div>')


def render(_lang: str) -> None:
    st.html(f"<style>{_css()}</style>")
    toggle_col, ping_col, _ = st.columns([2.6, 1.8, 5])
    auto = toggle_col.toggle(f"Auto ping every {AUTO_PING_SECONDS}s", value=False, key="sm_auto")
    pinged = ping_col.button("\u21bb Ping now", key="sm_ping", use_container_width=True, disabled=auto)
    if _DATA not in st.session_state or pinged:
        _refresh()
    st.fragment(run_every=AUTO_PING_SECONDS if auto else None)(_render_body)(auto)
