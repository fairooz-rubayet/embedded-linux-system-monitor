# Embedded Linux System Monitor

[![CI](https://github.com/fairooz-rubayet/embedded-linux-system-monitor/actions/workflows/ci.yml/badge.svg)](https://github.com/fairooz-rubayet/embedded-linux-system-monitor/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![C11](https://img.shields.io/badge/C-11-blue.svg)](c/cmonitor.c)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**Embedded Linux system monitoring** — CPU, memory, disk, uptime, process and
temperature telemetry read directly from `/proc` and `/sys`, reported as JSON
or a terminal dashboard, deployable as a systemd service. A small C probe
(`cmonitor`) covers the same ground natively, and a seeded simulator keeps
everything demoable on any platform.

## Quick start

```bash
git clone https://github.com/fairooz-rubayet/embedded-linux-system-monitor.git
cd embedded-linux-system-monitor
pip install -e ".[test]"   # plain `pip install -e .` skips the test deps

elmonitor snapshot                    # live /proc snapshot (Linux) or simulated elsewhere
elmonitor snapshot --json             # machine-readable snapshot
elmonitor watch --interval 2 --json   # NDJSON stream (what the systemd unit runs)
elmonitor demo                        # simulated walkthrough, works anywhere
elmonitor service                     # print the systemd unit + install steps
```

Python API:

```python
from elmon import get_provider

provider = get_provider("auto")       # LinuxProvider on Linux, SimulatedProvider elsewhere
snap = provider.snapshot()
print(snap["cpu"], snap["memory"], snap["temperature_c"])
```

## How it works

```mermaid
flowchart LR
    subgraph Linux host
        P[/proc/stat, meminfo, uptime<br/>loadavg, pid stat/] --> LP[LinuxProvider]
        S[/sys/class/thermal, hwmon/] --> LP
        D[statvfs /] --> LP
    end
    SIM[SimulatedProvider<br/>seeded demo data] --> COL
    LP --> COL[Snapshot dict<br/>JSON schema]
    COL --> DASH[Terminal dashboard]
    COL --> JSON[NDJSON stream]
    JSON --> LOG[/var/log/elmonitor.jsonl]
    CM[cmonitor.c<br/>native C probe] --> JSON2[JSON lines]
```

1. **CPU** — aggregate jiffies from `/proc/stat`; usage percent is computed
   between successive snapshots (second call onwards), since-boot on the first.
2. **Memory** — `MemTotal`/`MemAvailable` (with a `MemFree+Buffers+Cached`
   fallback for very old kernels).
3. **Processes** — per-PID `/proc/<pid>/stat` parsing that copes with spaces
   and parentheses inside `comm`, ranked by RSS.
4. **Temperatures** — every `thermal_zone*/temp` and `hwmon*/temp*_input`
   reading under `/sys/class`; when the host exposes no sensor the field is
   `null`, never fabricated.
5. **GPIO** — a small abstraction (`elmon/gpio.py`) with `NullGPIO` (no Pi
   attached) and `SimulatedGPIO` implementations. A real Raspberry Pi
   backend is intentionally not faked: no Pi hardware was available during
   development (see Limitations).

## Demo output

```text
$ elmonitor demo
elmonitor snapshot (provider: simulated)
--------------------------------------------------------------
CPU %    19.2     [####------------------]
MEM %    47.3     [##########------------]  (3.8 / 8.0 GiB used)
DISK %   46.1     [##########------------]  (/)
uptime  3601.0 s   loadavg 0.35 0.29 0.23
temp    max 46.0 C
procs   3 total, top by RSS:
  pid 101     elmonitor           18432 KiB [R]
  pid 102     systemd             12288 KiB [S]
  pid 103     sshd                 6144 KiB [S]
```

On Linux, `elmonitor snapshot` shows the same layout from your real
`/proc` and `/sys`; `--provider simulated` forces the demo data anywhere.

## C component and systemd service

```bash
gcc -std=c11 -O2 -Wall -Wextra -o cmonitor c/cmonitor.c
./cmonitor 2        # two JSON snapshots, 1s apart (Linux only)

# systemd (Linux, as root; see scripts/install-service.sh):
sudo scripts/install-service.sh
journalctl -u elmonitor -f            # service logs
tail -f /var/log/elmonitor.jsonl      # NDJSON telemetry stream
```

## Package layout

```
src/elmon/
├── providers.py   # /proc+/sys parsing, Linux & simulated providers
├── dashboard.py   # terminal rendering
├── gpio.py        # GPIO abstraction (Null / Simulated; Pi backend TODO)
└── cli.py         # elmonitor snapshot|watch|demo|service
c/cmonitor.c             # native C probe (meminfo/uptime/loadavg -> JSON)
systemd/elmonitor.service
scripts/install-service.sh
CMakeLists.txt           # optional C build (gcc one-liner above also works)
```

## Testing

```bash
pip install -e ".[test]"
pytest
```

**24 tests** cover: `/proc` text parsers against fixtures (CPU jiffies and
percent maths, meminfo with/without `MemAvailable`, uptime/loadavg,
process-stat lines with spaces in `comm`), simulated-provider schema and
determinism, provider auto-selection, GPIO behaviours, CLI
snapshot/watch/demo/service output, and a real `/proc` snapshot test that
runs on Linux CI. The C probe is built and smoke-run in CI on Ubuntu.

## Limitations and future work

- The simulated provider is for demos/tests on non-Linux hosts; its values
  are synthetic and always labelled `provider: "simulated"`.
- Temperature readings depend entirely on what the host kernel exposes via
  `/sys/class/thermal`/`hwmon`; many VMs/containers expose none (`null`).
- Per-process CPU% is not computed (lifetime utime/stime ticks are reported
  instead); adding interval-based per-process CPU is a natural extension.
- No Raspberry Pi GPIO backend yet (interface + simulations only) and no
  hardware was tested; wiring a real Pi backend needs `gpiozero` on a Pi.
- The systemd unit assumes `/usr/local/bin/elmonitor`; adjust `ExecStart`
  if you install into a virtualenv.

## License

[MIT](LICENSE)
