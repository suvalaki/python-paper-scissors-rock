"""The selected state representation cannot become an action identity."""

from game_engine.domain.choices import ChoiceId
from game_engine.domain.identities import DecisionId
from policy_support.tabular.contracts.base import LearnerBackend
from policy_support.tabular.identities import StateId


def wrong_state(
    backend: LearnerBackend[StateId, ChoiceId, tuple[float, ...]], decision: DecisionId
) -> None:
    backend.prepare(decision, ChoiceId(0))
