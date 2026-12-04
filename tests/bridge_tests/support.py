"""Small deterministic core environments for real wrapper equivalence tests."""

from dataclasses import replace
from typing import override

from game_engine.domain.choices import ChoiceCatalogue, ChoiceId
from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import SessionContext
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation
from game_engine.domain.transitions import Terminated, Transition
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_pettingzoo.environment import MatrixParallel
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.space import HistorySpace

type Record = Transition[MatrixObservation[ChoiceId], ChoiceId]


class TerminalEnvironment(MatrixEnvironment[ChoiceId]):
    @override
    def step(self, actions: JointAction[ChoiceId], /) -> Record:
        return replace(super().step(actions), ending=Terminated())


class CommitFailureEnvironment(MatrixEnvironment[ChoiceId]):
    @override
    def step(self, actions: JointAction[ChoiceId], /) -> Record:
        super().step(actions)
        raise RuntimeError("uncertain failure after commitment")


class ResetFailureEnvironment(MatrixEnvironment[ChoiceId]):
    @override
    def reset(
        self, context: SessionContext, /
    ) -> PlayerPair[MatrixObservation[ChoiceId]]:
        super().reset(context)
        raise RuntimeError("uncertain failure during reset")


def bridge(
    round_limit: int = 3,
    history: int = 2,
    environment_type: type[MatrixEnvironment[ChoiceId]] = MatrixEnvironment[ChoiceId],
) -> MatrixParallel[ChoiceId]:
    spec = MatrixSpecification(
        ChoiceCatalogue((ChoiceId(9), ChoiceId(2))), ((0.0, 2.0), (-2.0, 0.0))
    )
    core = environment_type(ZeroSumMatrixRules(spec))
    return MatrixParallel(
        core, spec, HistorySpace(2, history, TableLimits(1000, 2000, 8000)), round_limit
    )
