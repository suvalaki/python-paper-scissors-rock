"""Validated configuration cannot be changed into an invalid request afterward."""

import pytest
from pydantic import BaseModel, ValidationError
from pydantic_settings import CliApp

from fixed_policy.settings import FixedPolicySettings
from random_policy.settings import RandomPolicySettings
from rock_paper_scissors.commands import PlayCommand
from rock_paper_scissors.game import Gesture
from rock_paper_scissors.settings import GameSettings


def assert_frozen(model: BaseModel, attribute: str, value: object) -> None:
    with pytest.raises(ValidationError, match="frozen"):
        setattr(model, attribute, value)


def test_play_command_is_frozen() -> None:
    command = PlayCommand(opponent=FixedPolicySettings[Gesture](choice=Gesture.ROCK))
    assert_frozen(command, "rounds", 0)
    assert command.rounds == 3


def test_parsed_settings_and_arguments_are_frozen() -> None:
    parsed = CliApp.run(GameSettings, cli_args=["play", "random"])
    assert parsed.play is not None
    assert_frozen(parsed.play, "rounds", 0)
    assert_frozen(parsed, "play", None)


def test_policy_configuration_is_frozen() -> None:
    random = RandomPolicySettings[Gesture](seed=0)
    fixed = FixedPolicySettings[Gesture](choice=Gesture.ROCK)
    assert_frozen(random, "seed", -1)
    assert_frozen(fixed, "choice", Gesture.PAPER)
    assert random.seed == 0
    assert fixed.choice is Gesture.ROCK
