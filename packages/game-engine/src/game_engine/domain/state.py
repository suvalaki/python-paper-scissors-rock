"""Public scalar state contains completed information only."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import PlayerId, SessionContext
from game_engine.domain.players import PlayerPair
from game_engine.domain.rewards import Reward
from game_engine.domain.specification import MatrixSpecification


@dataclass(frozen=True, slots=True)
class RoundResult[ActionT]:
    """A revealed action pair and its rewards, without recursive history."""

    actions: JointAction[ActionT]
    rewards: PlayerPair[Reward]


@dataclass(frozen=True, slots=True)
class MatrixState[ActionT]:
    """The environment's canonical scores and latest completed round."""

    context: SessionContext
    scores: PlayerPair[Reward]
    latest: RoundResult[ActionT] | None = None

    @property
    def completed_rounds(self) -> int:
        return 0 if self.latest is None else self.latest.actions.decision.round_number


@dataclass(frozen=True, slots=True)
class MatrixObservation[ActionT: Hashable]:
    """A player's view shares the immutable specification and public state."""

    player: PlayerId
    specification: MatrixSpecification[ActionT]
    state: MatrixState[ActionT]

    @property
    def actions(self) -> tuple[ActionT, ...]:
        return self.specification.catalogue.actions
