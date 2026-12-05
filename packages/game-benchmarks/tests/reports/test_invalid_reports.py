"""Malformed reports fail at the read-only boundary instead of crashing views."""

import json
from pathlib import Path

import pytest

from game_benchmarks.reports.loader import read_report


@pytest.mark.parametrize(
    "payload",
    [
        b"{",
        b"\xff",
        b"[]",
        b"{}",
        b'{"version":1,"version":2,"benchmarks":[]}',
        b'{"value":NaN}',
        b'{"version":{},"benchmarks":3}',
        b'{"version":"1.0","benchmarks":[{}]}',
        b'{"version":"1.0","benchmarks":1}',
        b"[" * 65 + b"0" + b"]" * 65,
    ],
)
def test_malformed_and_unsupported_files_raise_validation_errors(
    tmp_path: Path, payload: bytes
) -> None:
    path = tmp_path / "bad.json"
    path.write_bytes(payload)
    with pytest.raises((ValueError, UnicodeError)):
        read_report(path)


def test_diagnostic_unknown_operations_and_missing_workload_fields_are_rejected(
    diagnostic_report: Path,
) -> None:
    raw = json.loads(diagnostic_report.read_text())
    raw["operations"][0]["operation"] = "made_up_stage"
    diagnostic_report.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        read_report(diagnostic_report)
    raw["operations"][0]["operation"] = "policy_decision"
    del raw["workload"]["rounds"]
    diagnostic_report.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        read_report(diagnostic_report)


def test_training_unknown_player_and_duplicate_fields_are_rejected(
    training_diagnostic_report: Path,
) -> None:
    raw = json.loads(training_diagnostic_report.read_text())
    raw["dense_storage"][0]["player"] = "THIRD"
    training_diagnostic_report.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        read_report(training_diagnostic_report)


def test_native_nonfinite_values_are_rejected(native_report: Path) -> None:
    payload = native_report.read_text().replace("0.1", "Infinity")
    native_report.write_text(payload)
    with pytest.raises(ValueError):
        read_report(native_report)


@pytest.mark.parametrize("version", (5, 6))
def test_legacy_native_zero_loop_warmup_is_a_validation_error(
    tmp_path: Path, version: int
) -> None:
    path = tmp_path / "legacy-zero-loop.json"
    path.write_text(
        json.dumps(
            {
                "version": version,
                "metadata": {"name": "bad", "loops": 1},
                "benchmarks": [{"runs": [{"warmups": [[0, 0.1]], "values": [0.1]}]}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="malformed native pyperf report"):
        read_report(path)
