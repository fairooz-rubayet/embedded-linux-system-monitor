"""Tests for /proc and /sys text parsers (fixture-driven)."""
import pytest

from elmon.providers import (
    cpu_percent,
    memory_summary,
    parse_cpu_times,
    parse_loadavg,
    parse_meminfo,
    parse_process_stat,
    parse_uptime,
)

STAT = """cpu  100 0 100 800 0 10 0 0 0 0
cpu0 50 0 50 400 0 5 0 0 0 0
intr 12345
"""

MEMINFO = """MemTotal:       16384000 kB
MemFree:         1024000 kB
MemAvailable:    8192000 kB
Buffers:          512000 kB
Cached:          2048000 kB
"""


class TestCpu:
    def test_parse(self):
        total, idle = parse_cpu_times(STAT)
        assert idle == 800
        assert total == 100 + 100 + 800 + 10

    def test_percent_busy(self):
        assert cpu_percent((1000, 800), (1200, 950)) == pytest.approx(25.0)

    def test_percent_idle_clock(self):
        assert cpu_percent((1000, 800), (1000, 800)) == 0.0

    def test_missing_line(self):
        with pytest.raises(ValueError):
            parse_cpu_times("meminfo-ish\n")


class TestMeminfo:
    def test_parse(self):
        info = parse_meminfo(MEMINFO)
        assert info["MemTotal"] == 16384000
        assert info["MemAvailable"] == 8192000

    def test_summary_with_available(self):
        s = memory_summary(parse_meminfo(MEMINFO))
        assert s["total_kb"] == 16384000
        assert s["available_kb"] == 8192000
        assert s["used_percent"] == pytest.approx(50.0)

    def test_summary_fallback_without_available(self):
        info = {"MemTotal": 1000, "MemFree": 100, "Buffers": 50, "Cached": 150}
        s = memory_summary(info)
        assert s["available_kb"] == 300
        assert s["used_percent"] == pytest.approx(70.0)


class TestUptimeLoadavg:
    def test_uptime(self):
        assert parse_uptime("12345.67 9012.34\n") == pytest.approx(12345.67)

    def test_loadavg(self):
        assert parse_loadavg("0.42 0.35 0.30 2/123 4567") == (0.42, 0.35, 0.30)


class TestProcessStat:
    LINE = ("42 (my proc) S 1 42 42 0 -1 4194304 100 0 0 0 77 33 0 0 "
            "20 0 3 0 100 1000000 25 18446744073709551615 1 1 0 0 0 0")

    def test_parse_with_spaces_in_name(self):
        info = parse_process_stat(self.LINE)
        assert info["pid"] == 42
        assert info["name"] == "my proc"
        assert info["state"] == "S"
        assert info["utime_ticks"] == 77
        assert info["stime_ticks"] == 33
        assert info["rss_pages"] == 25
