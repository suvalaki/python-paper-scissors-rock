"""Every history strategy is configured, serialized, and fed back by the app."""

import io

import pytest
from pydantic_settings import SettingsError

from context_matching_policy.settings import ContextMatchingPolicySettings
from counter_last_policy.settings import CounterLastPolicySettings
from cumulative_frequency_policy.settings import CumulativeFrequencyPolicySettings
from game_engine.domain.outcomes import CancelledSession, CompletedSession
from imitate_winner_policy.settings import ImitateWinnerPolicySettings
from mirror_last_policy.settings import MirrorLastPolicySettings
from outcome_conditioned_policy.settings import OutcomeConditionedPolicySettings
from recency_weighted_policy.settings import RecencyWeightedPolicySettings
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.commands import OpponentSettings, PlayCommand
from rock_paper_scissors.game import Gesture
from transition_response_policy.settings import TransitionResponsePolicySettings
from win_stay_lose_counter_policy.settings import WinStayLoseCounterPolicySettings
from windowed_frequency_policy.settings import WindowedFrequencyPolicySettings

SETTINGS: tuple[OpponentSettings, ...] = (
    MirrorLastPolicySettings[Gesture](),
    CounterLastPolicySettings[Gesture](),
    WinStayLoseCounterPolicySettings[Gesture](),
    ImitateWinnerPolicySettings[Gesture](),
    CumulativeFrequencyPolicySettings[Gesture](),
    WindowedFrequencyPolicySettings[Gesture](),
    RecencyWeightedPolicySettings[Gesture](),
    OutcomeConditionedPolicySettings[Gesture](),
    TransitionResponsePolicySettings[Gesture](),
    ContextMatchingPolicySettings[Gesture](),
)


@pytest.mark.parametrize("settings", SETTINGS)
def test_all_history_commands_round_trip_and_play_with_feedback(
    settings: OpponentSettings,
) -> None:
    app = GameApplication()
    command = app.configure(["play", "--rounds", "3", settings.kind])
    assert type(command.opponent) is type(settings)
    restored = PlayCommand.model_validate_json(command.model_dump_json())
    assert type(restored.opponent) is type(settings)
    assert restored == command
    source, output = io.StringIO("paper\nscissors\nrock\n"), io.StringIO()
    plan = app.build(command, source, output)
    assert len(plan.feedback.second) == 1
    report = plan.run()
    assert isinstance(report.outcome, CompletedSession), report.diagnostics
    assert report.outcome.progress.completed_rounds == 3
    assert "Round 1: you=paper, computer=rock" in output.getvalue()
    assert "computer=scissors" in output.getvalue()
    assert not report.diagnostics


def test_mirror_only_sees_previous_completed_human_move_and_plan_resets() -> None:
    app = GameApplication()
    command = app.configure(["play", "--rounds", "3", "mirror-last"])
    output = io.StringIO()
    plan = app.build(command, io.StringIO("paper\nscissors\nrock\n" * 2), output)
    for _ in range(2):
        assert isinstance(plan.run().outcome, CompletedSession)
    text = output.getvalue()
    for expected in (
        "Round 1: you=paper, computer=rock",
        "Round 2: you=scissors, computer=paper",
        "Round 3: you=rock, computer=scissors",
    ):
        assert text.count(expected) == 2


@pytest.mark.parametrize("settings", SETTINGS)
def test_eof_before_first_round_finishes_history_policy_cleanly(
    settings: OpponentSettings,
) -> None:
    command = PlayCommand(opponent=settings)
    report = GameApplication().play(command, io.StringIO(), io.StringIO())
    assert isinstance(report.outcome, CancelledSession)
    assert report.outcome.progress.completed_rounds == 0
    assert not report.diagnostics


def test_history_options_are_owned_by_policy_settings() -> None:
    app = GameApplication()
    command = app.configure(
        [
            "play",
            "context-matching",
            "--window",
            "8",
            "--depth",
            "2",
            "--minimum-support",
            "1",
        ]
    )
    assert isinstance(command.opponent, ContextMatchingPolicySettings)
    assert (
        command.opponent.window,
        command.opponent.depth,
        command.opponent.minimum_support,
    ) == (8, 2, 1)
    assert app.configure(["play", "windowed-frequency", "--window", "1"]).opponent == (
        WindowedFrequencyPolicySettings[Gesture](window=1)
    )
    assert app.configure(["play", "recency-weighted", "--window", "5"]).opponent == (
        RecencyWeightedPolicySettings[Gesture](window=5)
    )


def test_multiple_supported_opponents_are_rejected() -> None:
    from rock_paper_scissors.settings import PlayArguments

    values: dict[str, object] = {
        name: None
        for name in PlayArguments.model_fields
        if name not in ("rounds", "seed")
    }
    values["mirror_last"] = MirrorLastPolicySettings[Gesture]()
    values["counter_last"] = CounterLastPolicySettings[Gesture]()
    with pytest.raises(SettingsError, match="exactly one"):
        PlayArguments.model_validate(values).to_command()
