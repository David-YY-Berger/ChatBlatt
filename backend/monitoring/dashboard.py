# bs"d - lehagdil torah velahadir
"""Everything the /system_monitor page shows, gathered in one parallel "ping"."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from backend.monitoring import mcp_probe, system_stats
from backend.monitoring.audit import get_action_log, get_mcp_call_log
from backend.monitoring.mcp_probe import McpProbe
from backend.monitoring.models import ActionEvent, McpCallEvent
from backend.monitoring.store import RedisStatus, get_connection
from system_common.DeploymentSetup import get_deployment_setup


@dataclass
class DashboardData:
    setup: str
    fetched_at: float
    app: system_stats.SystemSnapshot
    mcp: McpProbe
    redis: RedisStatus
    actions: list[ActionEvent] = field(default_factory=list)
    actions_cap: int = 0
    mcp_calls: list[McpCallEvent] = field(default_factory=list)
    mcp_calls_cap: int = 0
    log_error: str = ""


def collect_dashboard() -> DashboardData:
    actions_log, mcp_log = get_action_log(), get_mcp_call_log()
    with ThreadPoolExecutor(max_workers=4) as pool:
        mcp_future = pool.submit(mcp_probe.probe)
        redis_future = pool.submit(get_connection().status)
        redis_status = redis_future.result()
        reads = None
        if redis_status.state == "connected":
            reads = (pool.submit(actions_log.recent), pool.submit(mcp_log.recent))
        app = system_stats.collect("web")
        data = DashboardData(
            setup=get_deployment_setup().value,
            fetched_at=time.time(),
            app=app,
            mcp=mcp_future.result(),
            redis=redis_status,
            actions_cap=actions_log.cap,
            mcp_calls_cap=mcp_log.cap,
        )
        if reads:
            try:
                data.actions, data.mcp_calls = reads[0].result(), reads[1].result()
            except Exception as exc:
                data.log_error = type(exc).__name__
    return data
