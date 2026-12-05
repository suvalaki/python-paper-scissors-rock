"""New shell requests preserve typed services and legacy configuration behavior."""

import io
from pathlib import Path

import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsError

from game_cli.experience.match import PreparedMatch
from game_cli.experience.models import PolicyIdentity
from game_cli.experience.state import MatchState
from game_cli.experience.terminal import ExperiencePresentationFactory
from game_cli.game import Record
from game_cli.sessions.control import PlaybackControl
from game_engine.domain.outcomes import CancelledSession, CompletedSession
from game_engine.duration.fixed import FixedRounds
from game_engine.duration.until_exit import UntilExit
from game_engine.runtime.results import RunReport
from rock_paper_scissors.experience.configuration import LibraryConfiguration
from rock_paper_scissors.experience.parsing import parse, resolve, resolve_settings
from rock_paper_scissors.experience.results import MatchResult, TextResult
from rock_paper_scissors.experience.service import RpsExperience
from rps_game_definition.game import Gesture


def run_match(
    match: PreparedMatch[Gesture], choices: str = ""
) -> tuple[RunReport[Record[Gesture]], MatchState[Gesture], str]:
    state = MatchState(match.information, match.catalogue, match.history_limit)
    output = io.StringIO()
    plan = match.build(
        io.StringIO(choices),
        output,
        ExperiencePresentationFactory(match.labels, state),
        PlaybackControl(),
    )
    state.bind(plan.context.session)
    report = plan.run()
    return report, state, output.getvalue()


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["welcome"],
        ["how-to-play"],
        ["policies", "list"],
        ["policies", "show", "fixed-rock"],
    ],
)
def test_text_queries_use_typed_shell_commands(
    args: list[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    result = resolve(args)
    assert isinstance(result, TextResult)
    assert result.text.strip()


def test_named_forever_match_keeps_one_policy_and_ends_with_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    result = resolve(["play", "--forever", "from-library", "--policy", "fixed-rock"])
    assert isinstance(result, MatchResult)
    report, state, output = run_match(result.match, "paper\nscissors\nq\n")
    assert isinstance(report.outcome, CancelledSession)
    assert report.outcome.progress.completed_rounds == 2
    assert state.statistics.snapshot().players.first.wins == 1
    assert state.statistics.snapshot().players.first.losses == 1
    assert "Always rock" in output
    assert "Statistics" in output


def test_watch_uses_two_selected_policies_and_the_existing_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    result = resolve(
        [
            "watch",
            "--rounds",
            "4",
            "--first",
            "fixed-rock",
            "--second",
            "fixed-paper",
            "--pace",
            "0",
        ]
    )
    assert isinstance(result, MatchResult)
    report, state, output = run_match(result.match)
    assert isinstance(report.outcome, CompletedSession)
    assert state.statistics.snapshot().players.second.wins == 4
    assert "Always rock" in output and "Always paper" in output


def test_legacy_direct_command_retains_configuration_and_match_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MATRIX_GAME_PLAY__ROUNDS", "2")
    result = resolve(["play", "fixed", "--choice", "rock"])
    assert isinstance(result, MatchResult)
    report, state, _ = run_match(result.match, "paper\npaper\n")
    assert isinstance(report.outcome, CompletedSession)
    assert state.statistics.snapshot().players.first.wins == 2


@pytest.mark.parametrize("seed", [1, 2, 3, 21])
def test_quick_play_selects_one_library_opponent_and_runs_until_exit(
    tmp_path: Path,
    seed: int,
) -> None:
    configuration = LibraryConfiguration(
        user_file=tmp_path / "missing.toml",
    )
    service = RpsExperience(configuration)
    expected = service.library.select_random(seed=seed)
    result = resolve_settings(
        parse(["quick-play", "--seed", str(seed)]), service=service
    )
    assert isinstance(result, MatchResult)
    identity = result.match.information.participants.second
    assert isinstance(identity, PolicyIdentity)
    assert identity.id == expected.id
    assert identity.id != "random"
    assert result.match.information.duration == "Until exit"
    report, state, _ = run_match(
        result.match, "rock\npaper\nscissors\nrock\npaper\nq\n"
    )
    assert isinstance(report.outcome, CancelledSession)
    assert report.outcome.progress.completed_rounds == 5
    assert state.statistics.snapshot().completed_rounds == 5
    assert result.match.information.participants.second is identity


def test_quick_play_cannot_be_configured_as_a_fixed_bounded_opponent() -> None:
    with pytest.raises(ValidationError):
        LibraryConfiguration.model_validate(
            {"quick_play_policy": "fixed-rock", "quick_rounds": 1}
        )


@pytest.mark.parametrize("args", [["--rounds", "1"], ["--forever"]])
def test_quick_play_rejects_removed_duration_options(args: list[str]) -> None:
    with pytest.raises(SettingsError):
        parse(["quick-play", *args])


def test_random_selection_is_seeded_and_selected_once(tmp_path: Path) -> None:
    service = RpsExperience(LibraryConfiguration(user_file=tmp_path / "missing.toml"))
    pool = ("fixed-rock", "fixed-paper")
    first = service.random_match(pool, FixedRounds(3), 21)
    second = service.random_match(pool, FixedRounds(3), 21)
    assert (
        first.information.participants.second == second.information.participants.second
    )
    report, _, _ = run_match(first, "rock\nrock\nrock\n")
    assert report.outcome.progress.completed_rounds == 3


@pytest.mark.parametrize(
    "args",
    [
        ["policies", "show", "missing"],
        ["play", "--forever", "--rounds", "2", "fixed", "--choice", "rock"],
    ],
)
def test_expected_request_errors_become_configuration_errors(args: list[str]) -> None:
    with pytest.raises((SettingsError, ValueError)):
        resolve(args)


def test_named_duration_comes_from_request_strategy(tmp_path: Path) -> None:
    service = RpsExperience(LibraryConfiguration(user_file=tmp_path / "missing.toml"))
    match = service.named_match("fixed-rock", UntilExit())
    assert match.information.duration == "Until exit"
