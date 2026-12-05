"""Make independent policy instances from an immutable playback slice."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.contracts.base import ConsolePresentation, TextInput
from game_cli.experience.match_base import ParticipantPlan
from game_cli.experience.participant_model import ConfiguredParticipant
from game_cli.experience.policy_plan import PolicyPlan
from game_cli.game import Observation
from game_cli.opponent import ConfiguredOpponent
from game_cli.playback.policy import PlaybackPolicy
from game_engine.domain.choices import ChoiceCatalogue


@dataclass(frozen=True, slots=True)
class PlaybackOpponent[ActionT: Hashable](ParticipantPlan[ActionT]):
    catalogue: ChoiceCatalogue[ActionT]
    actions: tuple[ActionT, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.actions, tuple) or not self.actions:
            raise ValueError("dataset playback requires a nonempty immutable slice")
        legal = set(self.catalogue.actions)
        if any(move not in legal for move in self.actions):
            raise ValueError("playback action is outside the game catalogue")

    @property
    def count(self) -> int:
        return len(self.actions)

    def prepare(self) -> ConfiguredOpponent[ActionT]:
        policy = PlaybackPolicy(self)
        return ConfiguredOpponent(policy, (policy,))

    @override
    def build(
        self,
        source: TextInput,
        presentation: ConsolePresentation[Observation[ActionT], ActionT],
    ) -> ConfiguredParticipant[ActionT]:
        return PolicyPlan(self.prepare()).build(source, presentation)
