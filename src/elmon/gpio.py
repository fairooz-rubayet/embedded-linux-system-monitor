"""GPIO abstraction for future Raspberry Pi integration.

The interface is deliberately tiny (``available``, ``set_high``,
``read``).  Two implementations ship:

* :class:`NullGPIO` - always unavailable; stands in on non-Pi hosts.
* :class:`SimulatedGPIO` - in-memory pin states, for tests/demos.

A real ``RPiGPIO`` backend (wrapping ``gpiozero``/``RPi.GPIO`` on a
Raspberry Pi under Linux) slots in here later without touching
callers; it is intentionally absent rather than faked, because no
Pi hardware was available during development.
"""
from __future__ import annotations

from typing import Dict, Optional


class NullGPIO:
    available = False

    def set_high(self, pin: int, high: bool) -> None:
        raise RuntimeError("GPIO unavailable on this host (no Raspberry Pi detected)")

    def read(self, pin: int) -> Optional[bool]:
        return None


class SimulatedGPIO:
    available = True

    def __init__(self) -> None:
        self._pins: Dict[int, bool] = {}

    def set_high(self, pin: int, high: bool) -> None:
        self._pins[int(pin)] = bool(high)

    def read(self, pin: int) -> Optional[bool]:
        return self._pins.get(int(pin))
