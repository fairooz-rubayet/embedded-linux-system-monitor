"""System telemetry providers: real ``/proc``/``/sys`` on Linux,
seeded simulation elsewhere (demo mode, never passed off as real).
"""
from __future__ import annotations

import os
import random
import shutil
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Pure parsers (unit-tested against fixture text)
# ---------------------------------------------------------------------------

def parse_cpu_times(stat_text: str) -> Tuple[int, int]:
    """(total, idle) jiffies from the aggregate ``cpu`` line of /proc/stat."""
    for line in stat_text.splitlines():
        if line.startswith("cpu "):
            fields = [int(v) for v in line.split()[1:]]
            idle = fields[3] + (fields[4] if len(fields) > 4 else 0)
            return sum(fields), idle
    raise ValueError("no aggregate cpu line in /proc/stat content")


def cpu_percent(prev: Tuple[int, int], cur: Tuple[int, int]) -> float:
    total_d = cur[0] - prev[0]
    idle_d = cur[1] - prev[1]
    if total_d <= 0:
        return 0.0
    return max(0.0, min(100.0, 100.0 * (1.0 - idle_d / total_d)))


def parse_meminfo(text: str) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].endswith(":"):
            try:
                out[parts[0][:-1]] = int(parts[1])
            except ValueError:
                continue
    return out


def parse_uptime(text: str) -> float:
    return float(text.split()[0])


def parse_loadavg(text: str) -> Tuple[float, float, float]:
    parts = text.split()
    return float(parts[0]), float(parts[1]), float(parts[2])


def parse_process_stat(text: str) -> Dict:
    """Parse one /proc/<pid>/stat line (comm may contain spaces/parens)."""
    open_paren = text.index("(")
    close_paren = text.rindex(")")
    pid = int(text[:open_paren].strip())
    name = text[open_paren + 1:close_paren]
    rest = text[close_paren + 2:].split()
    # rest[0]=state(field3); utime field14 -> rest[11]; stime field15 -> rest[12]; rss field24 -> rest[21]
    return {
        "pid": pid,
        "name": name,
        "state": rest[0],
        "utime_ticks": int(rest[11]),
        "stime_ticks": int(rest[12]),
        "rss_pages": int(rest[21]),
    }


def memory_summary(meminfo: Dict[str, int]) -> Dict:
    total = meminfo.get("MemTotal", 0)
    available = meminfo.get("MemAvailable")
    if available is None:
        available = (meminfo.get("MemFree", 0) + meminfo.get("Buffers", 0)
                     + meminfo.get("Cached", 0))
    used_pct = 100.0 * (1.0 - available / total) if total else 0.0
    return {"total_kb": total, "available_kb": available,
            "used_percent": round(used_pct, 1)}


def read_temperatures(sysfs: str = "/sys") -> List[Dict]:
    """Thermal-zone and hwmon Celsius readings; [] when unsupported."""
    readings: List[Dict] = []
    root = Path(sysfs)
    for zone in sorted(root.glob("class/thermal/thermal_zone*")):
        temp = zone / "temp"
        if temp.is_file():
            try:
                readings.append({"source": zone.name,
                                 "celsius": int(temp.read_text().strip()) / 1000.0})
            except (ValueError, OSError):
                continue
    for hwmon in sorted(root.glob("class/hwmon/hwmon*")):
        for temp in sorted(hwmon.glob("temp*_input")):
            try:
                readings.append({"source": temp.name,
                                 "celsius": int(temp.read_text().strip()) / 1000.0})
            except (ValueError, OSError):
                continue
    return readings


# ---------------------------------------------------------------------------
# Providers
# ---------------------------------------------------------------------------

class LinuxProvider:
    """Live telemetry from /proc, /sys and statvfs."""

    name = "linux"

    def __init__(self, proc: str = "/proc", sysfs: str = "/sys", process_limit: int = 10):
        self.proc = Path(proc)
        self.sysfs = sysfs
        self.process_limit = process_limit
        self._prev_cpu: Optional[Tuple[int, int]] = None

    def _read(self, rel: str) -> str:
        return (self.proc / rel).read_text(encoding="utf-8", errors="replace")

    def snapshot(self) -> Dict:
        cur_cpu = parse_cpu_times(self._read("stat"))
        if self._prev_cpu is None:
            cpu_pct = cpu_percent((0, 0), cur_cpu)
        else:
            cpu_pct = cpu_percent(self._prev_cpu, cur_cpu)
        self._prev_cpu = cur_cpu

        mem = memory_summary(parse_meminfo(self._read("meminfo")))
        usage = shutil.disk_usage("/")
        temps = read_temperatures(self.sysfs)
        return {
            "timestamp": time.time(),
            "provider": self.name,
            "cpu": {"usage_percent": round(cpu_pct, 1)},
            "memory": mem,
            "disk": {"path": "/", "total_bytes": usage.total,
                     "used_bytes": usage.used, "free_bytes": usage.free,
                     "used_percent": round(100.0 * usage.used / usage.total, 1) if usage.total else 0.0},
            "uptime_s": round(parse_uptime(self._read("uptime")), 1),
            "loadavg": list(parse_loadavg(self._read("loadavg"))),
            "temperature_c": max((t["celsius"] for t in temps), default=None),
            "temperatures": temps,
            "process_count": self._process_count(),
            "processes": self._processes(),
        }

    def _process_count(self) -> int:
        return sum(1 for p in self.proc.iterdir() if p.name.isdigit())

    def _processes(self) -> List[Dict]:
        page = os.sysconf("SC_PAGE_SIZE") if hasattr(os, "sysconf") else 4096
        out = []
        for entry in self.proc.iterdir():
            if not entry.name.isdigit():
                continue
            try:
                info = parse_process_stat((entry / "stat").read_text(errors="replace"))
            except (OSError, ValueError, IndexError):
                continue
            info["rss_kb"] = max(0, info.pop("rss_pages") * page // 1024)
            out.append(info)
        out.sort(key=lambda d: -d["rss_kb"])
        return out[: self.process_limit]


class SimulatedProvider:
    """Deterministic synthetic readings for demo/non-Linux hosts."""

    name = "simulated"

    def __init__(self, seed: int = 2077):
        self._rng = random.Random(seed)
        self._cpu = 22.0
        self._ticks = 0
        self._uptime = 3600.0

    def snapshot(self) -> Dict:
        rng = self._rng
        self._ticks += 1
        self._uptime += 1.0
        self._cpu = max(2.0, min(92.0, self._cpu + rng.uniform(-9, 9)))
        mem_used_pct = 38.0 + 14.0 * (0.5 + 0.5 * _sine(self._ticks / 6.0)) + rng.uniform(-1.5, 1.5)
        total_kb = 8 * 1024 * 1024
        return {
            "timestamp": time.time(),
            "provider": self.name,
            "cpu": {"usage_percent": round(self._cpu, 1)},
            "memory": {"total_kb": total_kb,
                       "available_kb": int(total_kb * (1 - mem_used_pct / 100.0)),
                       "used_percent": round(mem_used_pct, 1)},
            "disk": {"path": "/", "total_bytes": 256 * 1024 ** 3,
                     "used_bytes": 118 * 1024 ** 3, "free_bytes": 138 * 1024 ** 3,
                     "used_percent": 46.1},
            "uptime_s": self._uptime,
            "loadavg": [round(self._cpu / 100.0 * 1.8, 2),
                        round(self._cpu / 100.0 * 1.5, 2),
                        round(self._cpu / 100.0 * 1.2, 2)],
            "temperature_c": round(44.0 + 8.0 * self._cpu / 100.0 + rng.uniform(-0.8, 0.8), 1),
            "temperatures": [],
            "process_count": 3,
            "processes": [
                {"pid": 101, "name": "elmonitor", "state": "R",
                 "utime_ticks": 1200 * self._ticks, "stime_ticks": 80 * self._ticks, "rss_kb": 18432},
                {"pid": 102, "name": "systemd", "state": "S",
                 "utime_ticks": 9000, "stime_ticks": 3000, "rss_kb": 12288},
                {"pid": 103, "name": "sshd", "state": "S",
                 "utime_ticks": 400, "stime_ticks": 210, "rss_kb": 6144},
            ],
        }


def _sine(x: float) -> float:
    import math
    return math.sin(x)


def get_provider(choice: str = "auto"):
    if choice == "simulated":
        return SimulatedProvider()
    if choice == "linux":
        if not Path("/proc/stat").exists():
            raise RuntimeError("/proc not found: this provider needs Linux")
        return LinuxProvider()
    if choice == "auto":
        return LinuxProvider() if Path("/proc/stat").exists() else SimulatedProvider()
    raise ValueError("unknown provider %r (want auto, linux or simulated)" % choice)
