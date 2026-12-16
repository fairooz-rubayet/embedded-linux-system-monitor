"""Tests for the elmonitor CLI."""
import json

from elmon.cli import main


class TestCli:
    def test_demo(self, capsys):
        assert main(["demo"]) == 0
        out = capsys.readouterr().out
        assert "demo OK" in out
        assert "simulated" in out

    def test_snapshot_simulated_json(self, capsys):
        assert main(["snapshot", "--provider", "simulated", "--json"]) == 0
        snap = json.loads(capsys.readouterr().out)
        assert snap["provider"] == "simulated"
        assert "cpu" in snap and "memory" in snap

    def test_snapshot_text(self, capsys):
        assert main(["snapshot", "--provider", "simulated"]) == 0
        out = capsys.readouterr().out
        assert "CPU %" in out and "DISK %" in out

    def test_watch_iterations_ndjson(self, capsys):
        assert main(["watch", "--provider", "simulated", "--iterations", "2",
                     "--interval", "0", "--json"]) == 0
        lines = capsys.readouterr().out.strip().splitlines()
        assert len(lines) == 2
        assert json.loads(lines[0])["provider"] == "simulated"

    def test_service_prints_unit(self, capsys):
        assert main(["service"]) == 0
        out = capsys.readouterr().out
        assert "[Unit]" in out and "systemctl enable" in out
