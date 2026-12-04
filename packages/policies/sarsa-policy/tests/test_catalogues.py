"""Indexed domain identities, catalogue sizes and numeric precision boundaries."""

import pytest
from tabular_policy_tests.generic_game import play_spec

from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from game_engine.domain.identities import PlayerId
from game_engine.domain.outcomes import CompletedSession, FailedSession
from game_engine.domain.specification import MatrixSpecification
from policy_support.tabular.options import TablePolicyOptions
from policy_support.tabular.precision import ValuePrecision
from sarsa_policy.builder import SarsaPolicyBuilder


@pytest.mark.parametrize("count", [1, 3, 9])
@pytest.mark.parametrize("player", list(PlayerId))
def test_arbitrary_catalogue_order_and_both_player_positions(
    count: int, player: PlayerId
) -> None:
    catalogue = ChoiceCatalogue(tuple(ChoiceId(90 - i * 3) for i in range(count)))
    rewards = tuple(tuple(float(j - i) for j in range(count)) for i in range(count))
    spec = MatrixSpecification(catalogue, rewards)
    policy = SarsaPolicyBuilder[ChoiceId](seed=17).build(catalogue)
    result = play_spec(policy, spec, player)
    assert isinstance(result.outcome, CompletedSession), result.diagnostics
    data = policy.snapshot()
    assert data.table.metadata.specification == spec
    assert data.table.metadata.player is player and data.updates == 3
    assert len(data.table.values) == 2 + count**2


def test_online_float64_can_support_payoffs_rejected_by_float32() -> None:
    spec = MatrixSpecification(ChoiceCatalogue(("a", "b")), ((0.0, 1e40), (-1e40, 0.0)))
    small = SarsaPolicyBuilder[str](seed=17).build(spec.catalogue)
    failed = play_spec(small, spec, PlayerId.FIRST)
    assert (
        isinstance(failed.outcome, FailedSession)
        and failed.outcome.progress.completed_rounds == 0
    )
    precise = SarsaPolicyBuilder[str](
        TablePolicyOptions(precision=ValuePrecision.FLOAT64), seed=17
    ).build(spec.catalogue)
    result = play_spec(precise, spec, PlayerId.FIRST)
    assert isinstance(result.outcome, CompletedSession), result.diagnostics
    assert precise.snapshot().table.metadata.shape.precision is ValuePrecision.FLOAT64
