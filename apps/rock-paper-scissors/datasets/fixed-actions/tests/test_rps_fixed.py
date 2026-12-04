"""Application settings bind concrete gestures and reuse the provider."""

import pytest
from pydantic import ValidationError

from fixed_actions.builder import FixedActionsBuilder
from fixed_actions.settings import FixedActionsSettings
from rock_paper_scissors.game import STANDARD_GAME, Gesture
from rps_fixed_actions.settings import RpsFixedActionsSettings


def test_binding_matches_generic_generation() -> None:
    settings = RpsFixedActionsSettings(
        provider=FixedActionsSettings[Gesture](choice=Gesture.PAPER, record_count=3)
    )
    assert (
        settings.builder().build()
        == FixedActionsBuilder(STANDARD_GAME.catalogue, Gesture.PAPER, 3).build()
    )


def test_nested_environment_and_invalid_gesture(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RPS_FIXED_ACTIONS_PROVIDER__CHOICE", "scissors")
    monkeypatch.setenv("RPS_FIXED_ACTIONS_PROVIDER__RECORD_COUNT", "2")
    records = RpsFixedActionsSettings().builder().build().history.snapshot()
    assert all(r.action is Gesture.SCISSORS for r in records)
    with pytest.raises(ValidationError):
        RpsFixedActionsSettings.model_validate(
            {"provider": {"choice": "lizard", "record_count": 2}}
        )
