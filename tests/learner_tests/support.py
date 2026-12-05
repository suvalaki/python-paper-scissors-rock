"""Typed deterministic backend construction and session identities for tests."""

from uuid import UUID

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId, SessionId
from game_engine.domain.specification import MatrixSpecification
from policy_support.tabular.allocation.terminal_row import ReservedTerminalRow
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.space import HistorySpace
from skrl_policy_support.backend import SkrlBackend
from skrl_policy_support.parameters import LearningParameters
from skrl_policy_support.q_learning import QLearningBackend
from skrl_policy_support.sarsa import SarsaBackend

type BackendType = type[SarsaBackend[str]] | type[QLearningBackend[str]]


def backend(
    kind: BackendType = SarsaBackend[str], seed: int = 1, epsilon: float = 1
) -> SkrlBackend[str]:
    spec = MatrixSpecification(
        ChoiceCatalogue(("a", "b", "c")),
        ((0.0, 1.0, -1.0), (-1.0, 0.0, 1.0), (1.0, -1.0, 0.0)),
    )
    space = HistorySpace(
        3, 1, TableLimits(11, 33, 1000), terminal=ReservedTerminalRow()
    )
    metadata = TableMetadata(
        spec, PlayerId.FIRST, space.shape, ContinuingDiscountedReward(0.5)
    )
    return kind(metadata, space, LearningParameters(0.25, epsilon), seed)


def session(index: int = 1) -> SessionId:
    return SessionId(UUID(int=index))
