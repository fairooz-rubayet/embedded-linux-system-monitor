#!/usr/bin/env bash
# Install the elmonitor systemd service (Linux, must run as root).
# Steps mirror the README: create a system user, install the unit,
# reload systemd and enable the service.  Safe to re-run.
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "error: run this script with sudo (root required to install a systemd unit)" >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UNIT_SRC="${SCRIPT_DIR}/../systemd/elmonitor.service"
UNIT_DST="/etc/systemd/system/elmonitor.service"

if ! command -v elmonitor >/dev/null 2>&1; then
  echo "error: 'elmonitor' not on PATH. Install first: pip install ." >&2
  exit 1
fi

id -u elmonitor >/dev/null 2>&1 || useradd --system --no-create-home elmonitor
install -m 0644 "${UNIT_SRC}" "${UNIT_DST}"
touch /var/log/elmonitor.jsonl
chown elmonitor:elmonitor /var/log/elmonitor.jsonl || true

systemctl daemon-reload
systemctl enable --now elmonitor
echo "elmonitor service installed and started."
echo "Logs: journalctl -u elmonitor -f   |   tail -f /var/log/elmonitor.jsonl"
