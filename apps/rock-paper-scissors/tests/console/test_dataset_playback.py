"""Play a finite ordered dataset through the same CLI used for ordinary matches."""

import io
import json
from pathlib import Path

import pytest

from rock_paper_scissors.cli import main

MOVES = ("rock", "scissors", "rock", "paper", "scissors", "paper", "rock", "scissors")


@pytest.fixture
def series(tmp_path: Path) -> Path:
    path = tmp_path / "ordered actions.json"
    snapshot = {
        "format": "training-action-series-v1",
        "source": {"name": "mixed-moves", "revision": "v1"},
        "codec": "text-v1",
        "catalogue": ["rock", "paper", "scissors"],
        "actions": MOVES,
        "digest": "f4ce7fc9864d2965d155230585c2e0321481c286fb75bfc8422ddb8d395d2995",
    }
    path.write_text(json.dumps(snapshot), encoding="utf-8")
    return path


@pytest.fixture
def experiment(series: Path, tmp_path: Path) -> Path:
    document = {
        "kind": "dataset",
        "rounds": 2,
        "source": json.loads(series.read_bytes()),
        "partitions": {
            "train": {"start": 0, "stop": 4},
            "validation": {"start": 4, "stop": 6},
            "test": {"start": 6, "stop": 8},
        },
    }
    path = tmp_path / "split experiment.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def played_rows(output: str) -> tuple[str, ...]:
    live_rounds, _, _ = output.partition("Recent history")
    return tuple(
        line.partition(" -> ")[0].rsplit("=", 1)[-1]
        for line in live_rounds.splitlines()
        if " -> " in line
    )


def test_watch_consumes_all_rows_in_order_and_stops(
    series: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        main(
            ["watch", "--first", "fixed-paper", "--dataset", str(series), "--pace", "0"]
        )
        == 0
    )
    capture = capsys.readouterr()
    assert played_rows(capture.out) == MOVES
    assert "Completed 8 rounds." in capture.out
    assert not capture.err


@pytest.mark.parametrize(
    ("start", "rounds", "expected"), [(0, 1, ("rock",)), (1, 20, ("scissors",))]
)
def test_watch_respects_requested_rounds_and_selected_partition_end(
    experiment: Path,
    start: int,
    rounds: int,
    expected: tuple[str, ...],
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        main(
            [
                "watch",
                "--first",
                "fixed-paper",
                "--dataset",
                str(experiment),
                "--partition",
                "test",
                "--start",
                str(start),
                "--rounds",
                str(rounds),
                "--pace",
                "0",
                "--format",
                "json",
            ]
        )
        == 0
    )
    report = json.loads(capsys.readouterr().out)
    assert report["completed_rounds"] == len(expected)
    counts = report["statistics"]["second"]["actions"]
    assert {row["action"]: row["count"] for row in counts} == {
        gesture: expected.count(gesture) for gesture in ("rock", "paper", "scissors")
    }


def test_human_plays_validation_in_order_without_crossing_into_test(
    experiment: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("rock\nrock\nrock\n"))
    assert (
        main(
            [
                "play",
                "--dataset",
                str(experiment),
                "--partition",
                "validation",
                "--rounds",
                "9",
            ]
        )
        == 0
    )
    capture = capsys.readouterr()
    assert played_rows(capture.out) == MOVES[4:6]
    assert "Completed 2 rounds." in capture.out


@pytest.mark.parametrize("stop", ["q\n", ""])
def test_quit_or_eof_leaves_remaining_dataset_rows_unplayed(
    series: Path,
    stop: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("paper\n" + stop))
    assert main(["play", "--dataset", str(series), "--start", "1"]) == 0
    capture = capsys.readouterr()
    assert played_rows(capture.out) == MOVES[1:2]
    assert "Exited after 1 round" in capture.out


@pytest.mark.parametrize(
    "options",
    [
        ("play", "--start", "-1"),
        ("watch", "--first", "fixed-rock", "--start", "8"),
        ("play", "--partition", "validation", "--start", "2"),
        ("play", "--forever"),
        ("watch", "--first", "fixed-rock", "--second", "fixed-paper"),
        ("play", "fixed-paper"),
    ],
)
def test_invalid_dataset_requests_fail_before_any_move(
    experiment: Path, options: tuple[str, ...], capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([*options, "--dataset", str(experiment)]) == 2
    capture = capsys.readouterr()
    assert capture.err
    assert not played_rows(capture.out)


def test_invalid_snapshot_digest_is_rejected_before_play(
    series: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = json.loads(series.read_bytes())
    source["actions"].reverse()
    series.write_text(json.dumps(source), encoding="utf-8")
    assert (
        main(
            ["watch", "--first", "fixed-paper", "--dataset", str(series), "--pace", "0"]
        )
        == 2
    )
    capture = capsys.readouterr()
    assert capture.err
    assert not played_rows(capture.out)


@pytest.mark.parametrize(
    "options",
    [
        ("play", "fixed-paper", "--start", "1"),
        (
            "watch",
            "--first",
            "fixed-paper",
            "--second",
            "fixed-rock",
            "--partition",
            "test",
        ),
    ],
)
def test_dataset_bounds_require_a_dataset(
    options: tuple[str, ...], capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(list(options)) == 2
    assert "dataset" in capsys.readouterr().err.lower()
