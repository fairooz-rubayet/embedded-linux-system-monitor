"""Tests for providers and GPIO abstractions."""
import pytest

from elmon.gpio import NullGPIO, SimulatedGPIO
from elmon.providers import LinuxProvider, SimulatedProvider, get_provider

SNAPSHOT_KEYS = {"timestamp", "provider", "cpu", "memory", "disk",
                 "uptime_s", "loadavg", "temperature_c", "processes"}


class TestSimulatedProvider:
    def test_schema(self):
        snap = SimulatedProvider().snapshot()
        assert SNAPSHOT_KEYS <= set(snap)
        assert snap["provider"] == "simulated"
        assert 0.0 <= snap["cpu"]["usage_percent"] <= 100.0
        assert snap["memory"]["total_kb"] > 0

    def test_deterministic(self):
        a = SimulatedProvider(seed=7).snapshot()
        b = SimulatedProvider(seed=7).snapshot()
        assert a["cpu"] == b["cpu"]
        assert a["memory"] == b["memory"]

    def test_uptime_advances(self):
        p = SimulatedProvider()
        first = p.snapshot()["uptime_s"]
        second = p.snapshot()["uptime_s"]
        assert second > first


class TestGetProvider:
    def test_simulated_choice(self):
        assert isinstance(get_provider("simulated"), SimulatedProvider)

    def test_unknown_choice(self):
        with pytest.raises(ValueError):
            get_provider("bogus")

    def test_linux_provider_needs_proc(self):
        import pathlib
        if not pathlib.Path("/proc/stat").exists():
            with pytest.raises(RuntimeError):
                get_provider("linux")
        else:
            assert isinstance(get_provider("linux"), LinuxProvider)


class TestLinuxProvider:
    @pytest.mark.skipif(not __import__("pathlib").Path("/proc/stat").exists(),
                        reason="needs Linux /proc")
    def test_real_snapshot(self):
        snap = LinuxProvider().snapshot()
        assert SNAPSHOT_KEYS <= set(snap)
        assert snap["memory"]["total_kb"] > 0
        assert snap["process_count"] >= 1
        assert isinstance(snap["uptime_s"], float)


class TestGPIO:
    def test_null_gpio(self):
        gpio = NullGPIO()
        assert gpio.available is False
        assert gpio.read(4) is None
        with pytest.raises(RuntimeError):
            gpio.set_high(4, True)

    def test_simulated_gpio(self):
        gpio = SimulatedGPIO()
        assert gpio.available is True
        assert gpio.read(4) is None
        gpio.set_high(4, True)
        assert gpio.read(4) is True
        gpio.set_high(4, False)
        assert gpio.read(4) is False
