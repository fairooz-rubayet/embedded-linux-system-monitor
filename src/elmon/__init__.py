"""elmon: embedded Linux system monitoring from /proc and /sys.

Quick start::

    from elmon import get_provider

    provider = get_provider("auto")   # LinuxProvider on Linux, else simulated
    snap = provider.snapshot()
    print(snap["cpu"], snap["memory"], snap["temperature_c"])
"""
from .dashboard import format_snapshot
from .gpio import NullGPIO, SimulatedGPIO
from .providers import LinuxProvider, SimulatedProvider, get_provider

__version__ = "0.1.0"

__all__ = [
    "LinuxProvider",
    "SimulatedProvider",
    "get_provider",
    "format_snapshot",
    "NullGPIO",
    "SimulatedGPIO",
    "__version__",
]
