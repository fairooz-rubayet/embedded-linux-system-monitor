"""Terminal rendering of system snapshots."""
from __future__ import annotations

from typing import Dict


def _bar(pct: float, width: int = 22) -> str:
    filled = int(round(max(0.0, min(100.0, pct)) / 100.0 * width))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def format_snapshot(snap: Dict) -> str:
    cpu = snap["cpu"]["usage_percent"]
    mem = snap["memory"]
    disk = snap["disk"]
    temp = snap.get("temperature_c")
    lines = [
        "elmonitor snapshot (provider: %s)" % snap["provider"],
        "-" * 62,
        "CPU %%    %-8.1f %s" % (cpu, _bar(cpu)),
        "MEM %%    %-8.1f %s  (%.1f / %.1f GiB used)" % (
            mem["used_percent"], _bar(mem["used_percent"]),
            (mem["total_kb"] - mem["available_kb"]) / 1048576.0,
            mem["total_kb"] / 1048576.0),
        "DISK %%   %-8.1f %s  (%s)" % (disk["used_percent"], _bar(disk["used_percent"]), disk["path"]),
        "uptime  %.1f s   loadavg %s" % (
            snap["uptime_s"], " ".join("%.2f" % v for v in snap["loadavg"])),
        "temp    %s" % (("max %.1f C" % temp) if temp is not None else "n/a (no sensor exposed)"),
        "procs   %d total, top by RSS:" % snap["process_count"],
    ]
    for p in snap["processes"][:5]:
        lines.append("  pid %-7d %-16s %8d KiB [%s]"
                     % (p["pid"], p["name"][:16], p["rss_kb"], p["state"]))
    return "\n".join(lines)
