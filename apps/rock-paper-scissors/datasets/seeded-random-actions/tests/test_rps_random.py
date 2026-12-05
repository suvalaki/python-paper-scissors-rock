"""The RPS binding has no duplicated generator or hidden seed."""

import pytest
from pydantic import ValidationError

from rock_paper_scissors.game import STANDARD_GAME
from rps_seeded_random_actions.settings import RpsSeededRandomActionsSettings
from seeded_random_actions.builder import SeededRandomActionsBuilder
from seeded_random_actions.settings import SeededRandomActionsSettings


def test_application_binding_delegates() -> None:
    settings = RpsSeededRandomActionsSettings(
        provider=SeededRandomActionsSettings(record_count=6, seed=77)
    )
    assert (
        settings.builder().build()
        == SeededRandomActionsBuilder(STANDARD_GAME.catalogue, 6, 77).build()
    )


def test_nested_environment_requires_seed(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValidationError):
        RpsSeededRandomActionsSettings.model_validate({"provider": {"record_count": 3}})
    monkeypatch.setenv("RPS_RANDOM_ACTIONS_PROVIDER__RECORD_COUNT", "3")
    monkeypatch.setenv("RPS_RANDOM_ACTIONS_PROVIDER__SEED", "9")
    assert (
        len(RpsSeededRandomActionsSettings().builder().build().history.snapshot()) == 3
    )
