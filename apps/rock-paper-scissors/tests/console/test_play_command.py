"""A canonical play command carries one concrete supported policy configuration."""

import pytest
from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError

from fixed_policy.settings import FixedPolicySettings
from random_policy.settings import RandomPolicySettings
from rock_paper_scissors.commands import PlayCommand
from rock_paper_scissors.game import Gesture
from rock_paper_scissors.settings import GameSettings, PlayArguments


def test_command_preserves_exact_policy_settings() -> None:
    fixed = FixedPolicySettings[Gesture](choice=Gesture.PAPER)
    command = PlayCommand(opponent=fixed)
    assert command.opponent is fixed
    assert not hasattr(command, "random") and not hasattr(command, "fixed")
    loaded = PlayCommand.model_validate_json(command.model_dump_json())
    assert isinstance(loaded.opponent, FixedPolicySettings)
    assert loaded.opponent.choice is Gesture.PAPER
    random = RandomPolicySettings[Gesture](seed=0)
    assert PlayCommand(opponent=random).opponent is random
    with pytest.raises(ValidationError):
        PlayCommand.model_validate({"opponent": {"unknown": "policy"}})


def test_cli_parsing_adapter_selects_one_policy_model() -> None:
    parsed = CliApp.run(
        GameSettings, cli_args=["play", "--rounds", "2", "fixed", "--choice", "paper"]
    )
    assert parsed.play is not None
    command = parsed.play.to_command()
    assert command.rounds == 2
    assert isinstance(command.opponent, FixedPolicySettings)
    assert command.opponent.choice is Gesture.PAPER
    arguments: dict[str, object] = {
        name: None
        for name in PlayArguments.model_fields
        if name not in ("rounds", "seed")
    }
    arguments["random"] = RandomPolicySettings[Gesture]()
    arguments["fixed"] = FixedPolicySettings[Gesture](choice=Gesture.ROCK)
    with pytest.raises(SettingsError, match="exactly one"):
        PlayArguments.model_validate(arguments).to_command()
    with pytest.raises(SettingsError, match="select"):
        PlayArguments.model_validate({name: None for name in arguments}).to_command()


def test_policy_seed_overrides_session_seed_and_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RANDOM_POLICY_SEED", "7")
    parsed = CliApp.run(
        GameSettings, cli_args=["play", "--seed", "42", "random", "--seed", "0"]
    )
    assert parsed.play is not None
    command = parsed.play.to_command()
    assert command.seed == 42
    assert isinstance(command.opponent, RandomPolicySettings)
    assert command.opponent.seed == 0
