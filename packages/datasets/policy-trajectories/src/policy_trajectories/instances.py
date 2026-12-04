"""Retained identity references prevent shared state across players or resets."""

from collections.abc import Hashable

from game_engine.domain.choices import ChoiceCatalogue
from policy_trajectories.base import ManagedPolicy, TrajectoryPolicyFactory
from policy_trajectories.cleanup import ConstructionCleanup


class PolicyInstances[ActionT: Hashable]:
    def __init__(self) -> None:
        self._identities: dict[int, object] = {}

    def create(
        self,
        factory: TrajectoryPolicyFactory[ActionT],
        catalogue: ChoiceCatalogue[ActionT],
        seed: int,
        cleanup: ConstructionCleanup,
    ) -> ManagedPolicy[ActionT]:
        policy = factory.build(catalogue, seed)
        with ConstructionCleanup() as candidate:
            candidate.callback(policy.close)
            identity = policy.identity
            if id(identity) in self._identities:
                # A previously registered owner must be closed only once.
                candidate.pop_all()
                raise ValueError(
                    "trajectory factories must create independent policy instances"
                )
            self._identities[id(identity)] = identity
            cleanup.callback(policy.close)
            candidate.pop_all()
        return policy
