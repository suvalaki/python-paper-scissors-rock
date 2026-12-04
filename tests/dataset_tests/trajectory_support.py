"""Observable fixed-parameter factories exercise the lifecycle contract."""

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.feedback import PolicyFeedback, RoundCompleted, SessionFinished
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation
from policy_trajectories.base import ManagedPolicy, TrajectoryPolicyFactory
from policy_trajectories.provenance import FactoryRecipe

GAME = MatrixSpecification(
    ChoiceCatalogue(("left", "right")), ((0.0, -1.0), (1.0, 0.0))
)


class Fault(Enum):
    CHOOSE = auto()
    ROUND = auto()
    FINISH = auto()
    CLOSE = auto()


class ProbePolicy(ManagedPolicy[str]):
    def __init__(self, choice: str, fault: Fault | None = None) -> None:
        self.choice, self.fault = choice, fault
        self.events: list[PolicyFeedback[MatrixObservation[str], str]] = []
        self.observations: list[MatrixObservation[str]] = []
        self.closes = 0

    @property
    @override
    def identity(self) -> object:
        return self

    @override
    def choose(self, observation: MatrixObservation[str], /) -> str:
        self.observations.append(observation)
        if self.fault is Fault.CHOOSE:
            raise RuntimeError("choose failed")
        return self.choice

    @override
    def receive(self, feedback: PolicyFeedback[MatrixObservation[str], str], /) -> None:
        self.events.append(feedback)
        if (self.fault is Fault.ROUND and isinstance(feedback, RoundCompleted)) or (
            self.fault is Fault.FINISH and isinstance(feedback, SessionFinished)
        ):
            raise RuntimeError("feedback failed")

    @override
    def close(self) -> None:
        self.closes += 1
        if self.fault is Fault.CLOSE:
            raise RuntimeError("close failed")


@dataclass
class ProbeFactory(TrajectoryPolicyFactory[str]):
    choice: str
    fault: Fault | None = None
    created: list[ProbePolicy] = field(default_factory=list)

    @property
    @override
    def recipe(self) -> FactoryRecipe:
        return FactoryRecipe("probe", "1", self.choice)

    @override
    def build(self, catalogue: ChoiceCatalogue[str], seed: int) -> ManagedPolicy[str]:
        assert self.choice in catalogue.actions
        policy = ProbePolicy(self.choice, self.fault)
        self.created.append(policy)
        return policy
