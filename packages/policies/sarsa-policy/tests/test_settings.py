"""Policy-owned validated settings/builders and console composition."""

from io import StringIO

import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsError
from tabular_policy_tests.support import SPEC, play

from game_engine.domain.outcomes import CompletedSession
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.options import TablePolicyOptions
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.assembly import play_game
from rock_paper_scissors.commands import PlayCommand
from rock_paper_scissors.game import Gesture
from sarsa_policy.builder import SarsaPolicyBuilder
from sarsa_policy.settings import SarsaPolicySettings


@pytest.mark.parametrize(
    "field,value",
    [
        ("history", -1),
        ("history", True),
        ("discount", 1),
        ("discount", -1),
        ("discount", float("nan")),
        ("learning_rate", 0),
        ("learning_rate", True),
        ("epsilon", 2),
        ("seed", 2**64),
        ("max_bytes", 0),
        ("precision", "float16"),
    ],
)
def test_invalid_settings_are_rejected(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        SarsaPolicySettings[str].model_validate({field: value})


def test_builder_budget_validation_and_policy_seed_override() -> None:
    with pytest.raises(ValueError):
        SarsaPolicyBuilder[str](TablePolicyOptions(history=20)).build(SPEC.catalogue)
    with pytest.raises(ValueError):
        SarsaPolicyBuilder[str](
            TablePolicyOptions(limits=TableLimits(100, 100, 100))
        ).build(SPEC.catalogue)
    with pytest.raises(SettingsError):
        SarsaPolicySettings[str](history=20).build(SPEC.catalogue)
    first = SarsaPolicySettings[str](seed=17).build(SPEC.catalogue, seed=99)
    second = SarsaPolicyBuilder[str](seed=17).build(SPEC.catalogue, seed=3)
    play(first)
    play(second)
    assert first.snapshot() == second.snapshot()


def test_cli_opponent_serialization_and_feedback_registration() -> None:
    settings = SarsaPolicySettings[Gesture](history=1, seed=17)
    command = PlayCommand(rounds=3, opponent=settings)
    restored = PlayCommand.model_validate_json(command.model_dump_json())
    assert isinstance(restored.opponent, SarsaPolicySettings)
    configured = GameApplication().configure(
        ["play", "--rounds", "3", "sarsa", "--seed", "17"]
    )
    assert configured.opponent == settings
    output = StringIO()
    result = play_game(restored, StringIO("paper\npaper\npaper\n"), output)
    assert isinstance(result.outcome, CompletedSession), result.diagnostics
    assert result.outcome.progress.completed_rounds == 3
    assert "Final score" in output.getvalue()
