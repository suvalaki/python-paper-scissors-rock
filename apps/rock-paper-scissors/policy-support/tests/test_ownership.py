"""Concrete UI code contains no training and policy configurations import independently."""

import io
import subprocess
import sys
from importlib.metadata import distribution
from typing import override

import pytest

from rps_policy_support.entrypoints import missing_training


def test_game_cli_distribution_does_not_own_training_commands() -> None:
    scripts = {entry.name for entry in distribution("rock-paper-scissors").entry_points}
    assert not {
        "matrix-train",
        "rock-paper-scissors-train",
        "matrix-training-benchmark",
    }.intersection(scripts)
    owned = {entry.name for entry in distribution("rps-q-learning-policy").entry_points}
    assert {
        "matrix-train",
        "rock-paper-scissors-train",
        "matrix-training-benchmark",
    } <= owned
    code = (
        "import importlib.util,sys; import rps_sarsa_policy.settings, rps_q_learning_policy.frozen_settings; "
        "assert not {'rock_paper_scissors','policy_training','skrl','torch','numpy','game_cli'}.intersection(sys.modules)"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", code],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_optional_dependency_message_handles_closed_stderr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:

    class Unwritable(io.StringIO):
        @override
        def write(self, text: str, /) -> int:
            raise OSError("fixture closed pipe")

    monkeypatch.setattr(sys, "stderr", Unwritable())
    assert missing_training("rps-sarsa-policy") == 2
    closed = io.StringIO()
    closed.close()
    monkeypatch.setattr(sys, "stderr", closed)
    assert missing_training("rps-sarsa-policy") == 2
