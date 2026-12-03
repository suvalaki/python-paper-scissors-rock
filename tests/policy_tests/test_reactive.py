"""Reactive strategies must differ on loss and honour both player positions."""

import pytest

from counter_last_policy.builder import CounterLastPolicyBuilder
from game_engine.domain.identities import PlayerId
from imitate_winner_policy.builder import ImitateWinnerPolicyBuilder
from mirror_last_policy.builder import MirrorLastPolicyBuilder
from win_stay_lose_counter_policy.builder import WinStayLoseCounterPolicyBuilder

from .support import harness


@pytest.mark.parametrize("player", tuple(PlayerId))
def test_mirror_and_counter(player: PlayerId) -> None:
    mirror = harness(MirrorLastPolicyBuilder[int](), player)
    counter = harness(CounterLastPolicyBuilder[int](), player)
    assert mirror.choose() == counter.choose() == 0
    for opponent, expected_counter in ((0, 1), (1, 2), (2, 0)):
        mirror.advance(0, opponent)
        counter.advance(0, opponent)
        assert mirror.choose() == opponent
        assert counter.choose() == expected_counter
        assert counter.choose() == expected_counter


@pytest.mark.parametrize("player", tuple(PlayerId))
def test_win_stay_and_imitation(player: PlayerId) -> None:
    stay = harness(WinStayLoseCounterPolicyBuilder[int](), player)
    imitate = harness(ImitateWinnerPolicyBuilder[int](), player)
    for own, opponent, stay_action, imitation in (
        (1, 0, 1, 1),
        (2, 2, 2, 2),
        (0, 1, 2, 1),
    ):
        stay.advance(own, opponent)
        imitate.advance(own, opponent)
        assert stay.choose() == stay_action
        assert imitate.choose() == imitation
