"""Command-line interface: ``elmonitor``.

Usage:
    elmonitor snapshot [--json] [--provider auto|linux|simulated]
    elmonitor watch [--interval 2] [--iterations N] [--json]
    elmonitor demo
    elmonitor service            # print the systemd unit + install steps
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Optional, Sequence

from .dashboard import format_snapshot
from .providers import SimulatedProvider, get_provider

SYSTEMD_UNIT = """[Unit]
Description=Embedded Linux System Monitor (elmonitor)
After=network.target

[Service]
Type=simple
ExecStart=/usr/local/bin/elmonitor watch --interval 2 --json >> /var/log/elmonitor.jsonl
Restart=on-failure
RestartSec=5
User=elmonitor
StandardOutput=journal

[Install]
WantedBy=multi-user.target
"""


def _provider(choice: str):
    return get_provider(choice)


def _cmd_snapshot(args) -> int:
    snap = _provider(args.provider).snapshot()
    if args.json:
        print(json.dumps(snap, indent=2))
    else:
        print(format_snapshot(snap))
    return 0


def _cmd_watch(args) -> int:
    provider = _provider(args.provider)
    count = 0
    while args.iterations is None or count < args.iterations:
        snap = provider.snapshot()
        if args.json:
            print(json.dumps(snap), flush=True)
        else:
            print(format_snapshot(snap), flush=True)
        count += 1
        if args.iterations is None or count < args.iterations:
            time.sleep(args.interval)
    return 0


def _cmd_demo() -> int:
    print("elmonitor demo (simulated provider: no Linux /proc required)")
    print("=" * 62)
    provider = SimulatedProvider(seed=2077)
    snap = None
    for _ in range(3):
        snap = provider.snapshot()
        print(format_snapshot(snap))
        print("-" * 62)
    assert snap is not None and snap["provider"] == "simulated"
    print("JSON sample (first snapshot):")
    print(json.dumps(provider.snapshot(), indent=2)[:400], "...")
    print("demo OK")
    return 0


def _cmd_service() -> int:
    print(SYSTEMD_UNIT)
    print("# Install (Linux, as root):")
    print("#   cp elmonitor.service /etc/systemd/system/")
    print("#   useradd --system elmonitor 2>/dev/null || true")
    print("#   systemctl daemon-reload && systemctl enable --now elmonitor")
    print("# Or run scripts/install-service.sh (same steps, with checks).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="elmonitor", description="Embedded Linux system monitor")
    sub = parser.add_subparsers(dest="command", required=True)

    p_snap = sub.add_parser("snapshot", help="print one telemetry snapshot")
    p_snap.add_argument("--json", action="store_true")
    p_snap.add_argument("--provider", default="auto",
                        choices=["auto", "linux", "simulated"])

    p_watch = sub.add_parser("watch", help="stream snapshots periodically")
    p_watch.add_argument("--interval", type=float, default=2.0)
    p_watch.add_argument("--iterations", type=int, default=None)
    p_watch.add_argument("--json", action="store_true")
    p_watch.add_argument("--provider", default="auto",
                         choices=["auto", "linux", "simulated"])

    sub.add_parser("demo", help="simulated snapshots (works anywhere)")
    sub.add_parser("service", help="print systemd unit and install steps")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "snapshot":
        return _cmd_snapshot(args)
    if args.command == "watch":
        return _cmd_watch(args)
    if args.command == "demo":
        return _cmd_demo()
    return _cmd_service()


if __name__ == "__main__":
    sys.exit(main())
