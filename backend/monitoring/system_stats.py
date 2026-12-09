# bs"d - lehagdil torah velahadir
"""Server health snapshot (CPU, memory, disk, process) shared by the web app and the MCP server."""

from __future__ import annotations

import os
import platform
import shutil
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import psutil

_PROCESS = psutil.Process()
_STARTED_AT = _PROCESS.create_time()
_CGROUP_V2 = Path("/sys/fs/cgroup")
psutil.cpu_percent(None)
_PROCESS.cpu_percent(None)


@dataclass
class SystemSnapshot:
    role: str
    hostname: str
    platform: str
    python: str
    cpu_percent: float
    cpu_cores: int
    process_cpu_percent: float
    load_avg: list[float]
    memory_percent: float
    memory_used: int
    memory_total: int
    swap_percent: float
    process_rss: int
    disk_percent: float
    disk_used: int
    disk_total: int
    threads: int
    uptime_seconds: float
    container_memory_used: int | None = None
    container_memory_limit: int | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _container_memory() -> tuple[int | None, int | None]:
    """cgroup limits are what a container is really capped at (psutil reports the whole host)."""
    try:
        used = int((_CGROUP_V2 / "memory.current").read_text())
        raw_limit = (_CGROUP_V2 / "memory.max").read_text().strip()
        return used, None if raw_limit == "max" else int(raw_limit)
    except (OSError, ValueError):
        return None, None


def collect(role: str, extra: dict[str, Any] | None = None) -> SystemSnapshot:
    memory = psutil.virtual_memory()
    disk = shutil.disk_usage(os.path.abspath(os.sep))
    container_used, container_limit = _container_memory()
    try:
        load = [round(v, 2) for v in os.getloadavg()]
    except (AttributeError, OSError):
        load = []
    return SystemSnapshot(
        role=role,
        hostname=platform.node(),
        platform=f"{platform.system()} {platform.release()}",
        python=sys.version.split()[0],
        cpu_percent=psutil.cpu_percent(interval=0.2),
        cpu_cores=psutil.cpu_count() or 0,
        process_cpu_percent=_PROCESS.cpu_percent(None),
        load_avg=load,
        memory_percent=memory.percent,
        memory_used=memory.used,
        memory_total=memory.total,
        swap_percent=psutil.swap_memory().percent,
        process_rss=_PROCESS.memory_info().rss,
        disk_percent=disk.used / disk.total * 100 if disk.total else 0.0,
        disk_used=disk.used,
        disk_total=disk.total,
        threads=_PROCESS.num_threads(),
        uptime_seconds=time.time() - _STARTED_AT,
        container_memory_used=container_used,
        container_memory_limit=container_limit,
        extra=extra or {},
    )
