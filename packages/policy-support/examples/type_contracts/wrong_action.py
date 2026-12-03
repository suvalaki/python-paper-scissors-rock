"""State and action identities remain distinct in completed learning samples."""

from game_engine.domain.choices import ChoiceId
from policy_support.tabular.contracts.base import LearnerBackend
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample


def wrong_action(
    backend: LearnerBackend[StateId, ChoiceId, tuple[float, ...]],
    sample: LearningSample[StateId, StateId],
) -> None:
    backend.learn(sample)
