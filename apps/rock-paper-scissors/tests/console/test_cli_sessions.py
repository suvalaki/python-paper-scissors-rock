"""Exercise complete terminal sessions and settings failures in fresh processes."""

import os
import subprocess
import sys
from pathlib import Path

import pytest


def run_cli(args: tuple[str, ...], text: str = "") -> subprocess.CompletedProcess[str]:
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith(
            ("MATRIX_GAME_", "RPS_LIBRARY_", "RANDOM_POLICY_", "FIXED_POLICY_")
        )
    }
    return subprocess.run(
        [sys.executable, "-m", "rock_paper_scissors", *args],
        input=text,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
        env=environment,
    )


@pytest.mark.parametrize(
    "args",
    [
        ("--help",),
        ("play", "--help"),
        ("play", "fixed", "--help"),
        ("play", "mirror-last", "--help"),
        ("play", "context-matching", "--help"),
    ],
)
def test_help(args: tuple[str, ...]) -> None:
    result = run_cli(args)
    assert result.returncode == 0
    assert "usage:" in result.stdout
    assert "--kind" not in result.stdout
    assert not result.stderr


@pytest.mark.parametrize(
    "args,explanation",
    [
        (("play", "--help"), "policy options after"),
        (
            ("play", "--policy", "sarsa", "--", "--help"),
            "Lookback in completed joint rounds",
        ),
        (("play", "--policy", "fixed", "--", "--help"), "Always plays the configured"),
        (("policies", "--help"), "Preview/create builds a recipe"),
        (("policies", "import", "--help"), "writable user TOML"),
        (("watch", "--help"), "seconds between rounds"),
    ],
)
def test_help_explains_behavior_and_arguments(
    args: tuple[str, ...], explanation: str
) -> None:
    result = run_cli(args)
    assert result.returncode == 0 and explanation in result.stdout
    assert not result.stderr


@pytest.mark.parametrize("opponent", ["fixed-rock", "Always rock"])
def test_named_opponent_positional_runs_complete_game(opponent: str) -> None:
    result = run_cli(("play", opponent, "--rounds", "1"), "paper\n")
    assert result.returncode == 0 and "Completed 1 round" in result.stdout
    assert "Always rock" in result.stdout and "-> win" in result.stdout


def test_inline_configured_policy_runs_complete_game() -> None:
    result = run_cli(
        ("play", "--rounds", "1", "--policy", "fixed", "--", "--choice", "paper"),
        "scissors\n",
    )
    assert result.returncode == 0 and "Completed 1 round" in result.stdout
    assert "Fixed=paper -> win" in result.stdout


def test_complete_match_has_canonical_results() -> None:
    result = run_cli(
        ("play", "--rounds", "3", "fixed", "--choice", "rock"),
        "paper\nscissors\nrock\n",
    )
    assert result.returncode == 0, result.stderr
    live, _, recent = result.stdout.partition("Recent history")
    assert live.count("Round ") == recent.count("Round ") == 3
    assert (
        "-> win" in result.stdout
        and "-> loss" in result.stdout
        and "-> tie" in result.stdout
    )
    assert "Completed 3 rounds." in result.stdout
    assert "1 win, 1 loss, 1 draw; win rate 33.3%; score 0" in result.stdout


def test_no_arguments_show_welcome_without_waiting_for_input() -> None:
    result = run_cli(())
    assert result.returncode == 0
    assert "Rock / Paper / Scissors" in result.stdout
    assert "policies list" in result.stdout and "how-to-play" in result.stdout
    assert not result.stderr


@pytest.mark.parametrize(
    "args",
    [
        ("play",),
        ("play", "fixed"),
        ("play", "--rounds", "0", "random"),
        ("play", "--rounds", "-1", "random"),
        ("play", "--seed", "-1", "random"),
        ("play", "fixed", "--choice", "invalid"),
        ("play", "random", "--unknown", "value"),
        ("play", "windowed-frequency", "--window", "0"),
        ("play", "recency-weighted", "--window", "1.5"),
        ("play", "context-matching", "--window", "3", "--depth", "3"),
        ("play", "context-matching", "--minimum-support", "0"),
    ],
)
def test_configuration_errors(args: tuple[str, ...]) -> None:
    result = run_cli(args)
    assert result.returncode == 2
    assert "Configuration error:" in result.stderr
    assert "Traceback" not in result.stderr
    assert "Choose" not in result.stdout


def test_invalid_input_retries_without_advancing() -> None:
    result = run_cli(
        ("play", "--rounds", "1", "fixed", "--choice", "rock"),
        "\nwater\n4\n  PaPeR  \n",
    )
    assert result.returncode == 0
    assert result.stdout.count("Invalid choice") == 3
    live = result.stdout.partition("Recent history")[0]
    assert live.count("Round ") == 1
    assert "You=paper, Fixed=rock -> win" in result.stdout


@pytest.mark.parametrize(
    ("text", "rounds"), [("", 0), ("rock\n", 1), ("rock\nq\npaper\n", 1)]
)
def test_eof_and_quit_preserve_completed_rounds(text: str, rounds: int) -> None:
    result = run_cli(("play", "--rounds", "3", "fixed", "--choice", "rock"), text)
    assert result.returncode == 0
    unit = "round" if rounds == 1 else "rounds"
    assert f"Exited after {rounds} {unit}" in result.stdout
    assert result.stdout.partition("Recent history")[0].count("Round ") == rounds


def test_seeded_opponent_reproduces_moves() -> None:
    args = ("play", "--rounds", "6", "--seed", "42", "random")
    first = run_cli(args, "1\n2\n3\n1\n2\n3\n")
    second = run_cli(args, "1\n2\n3\n1\n2\n3\n")
    assert first.returncode == second.returncode == 0
    assert first.stdout == second.stdout


def test_watch_results_preserves_totals_and_omits_turns() -> None:
    args = (
        "watch",
        "--first",
        "fixed-rock",
        "--second",
        "fixed-paper",
        "--rounds",
        "4",
        "--pace",
        "0",
    )
    turns = run_cli(args)
    results = run_cli((*args, "--log-level", "results"))
    assert turns.returncode == results.returncode == 0
    summary = turns.stdout[turns.stdout.index("Completed 4 rounds.") :].split(
        "Recent history"
    )[0]
    assert results.stdout == summary
    assert "Always paper: 4 wins" in summary


def test_installed_console_entrypoint() -> None:
    entrypoint = Path(sys.executable).parent / (
        "matrix-game.exe" if sys.platform == "win32" else "matrix-game"
    )
    result = subprocess.run(
        [str(entrypoint), "play", "--rounds", "1", "fixed", "--choice", "paper"],
        input="scissors\n",
        text=True,
        capture_output=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "You=scissors, Fixed=paper -> win" in result.stdout
