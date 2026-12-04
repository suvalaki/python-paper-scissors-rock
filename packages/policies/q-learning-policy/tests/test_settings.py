"""Q-learning owns its validated CLI configuration and seed precedence."""

from io import StringIO

import pytest
from pydantic import ValidationError

from game_engine.domain.outcomes import CompletedSession
from q_learning_policy.settings import QLearningPolicySettings
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.assembly import play_game
from rock_paper_scissors.commands import PlayCommand
from rock_paper_scissors.game import Gesture


@pytest.mark.parametrize(
    "field,value",
    [
        ("history", True),
        ("discount", 1),
        ("learning_rate", 0),
        ("epsilon", float("nan")),
        ("epsilon", True),
        ("max_bytes", 0),
        ("seed", 2**64),
        ("precision", "float16"),
    ],
)
def test_invalid_settings(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        QLearningPolicySettings[str].model_validate({field: value})


def test_cli_configuration_serializes_and_registers_feedback() -> None:
    command = GameApplication().configure(
        [
            "play",
            "--rounds",
            "3",
            "q-learning",
            "--seed",
            "17",
            "--history",
            "0",
            "--discount",
            "0",
        ]
    )
    assert isinstance(command.opponent, QLearningPolicySettings)
    assert command.opponent.kind == "q-learning" and command.opponent.seed == 17
    restored = PlayCommand.model_validate_json(command.model_dump_json())
    assert isinstance(restored.opponent, QLearningPolicySettings)
    report = play_game(restored, StringIO("paper\npaper\npaper\n"), StringIO())
    assert isinstance(report.outcome, CompletedSession), report.diagnostics
    assert QLearningPolicySettings[Gesture]().model_config["frozen"] is True
