import os
import platform
import sys
import time
from typing import Any, Dict

from .registry import CapabilitySpec


SYSTEM_INFO_SPEC = CapabilitySpec(
    name="system.info",
    description="Retrieve basic system information from inside the assistant container.",
    schema={},
)


def _get_total_ram_bytes() -> int | None:
    try:
        pagesize = os.sysconf("SC_PAGE_SIZE")
        pages = os.sysconf("SC_PHYS_PAGES")
        return int(pagesize) * int(pages)
    except Exception:
        return None


def _get_uptime_seconds() -> float | None:
    try:
        with open("/proc/uptime", "r", encoding="utf-8") as f:
            content = f.read().strip().split()
            if not content:
                return None
            return float(content[0])
    except Exception:
        return None


def system_info(sqlite_path: str, args: Dict[str, Any]) -> Dict[str, Any]:
    _ = (sqlite_path, args)  # currently unused; keep signature consistent.
    uname = platform.uname()
    total_ram = _get_total_ram_bytes()
    uptime = _get_uptime_seconds()

    return {
        "platform": {
            "system": uname.system,
            "node": uname.node,
            "release": uname.release,
            "version": uname.version,
            "machine": uname.machine,
            "processor": uname.processor,
        },
        "python": {
            "version": sys.version.split()[0],
            "executable": sys.executable,
        },
        "runtime": {
            "pid": os.getpid(),
            "cpu_count": os.cpu_count(),
            "total_ram_gb": (total_ram / (1024**3)) if total_ram else None,
            "uptime_seconds": uptime,
        },
        "time": {"now_unix": time.time()},
    }

