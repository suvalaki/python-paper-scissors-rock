"""Static demonstrations of component relationships; no concrete engine runtime."""

from collections.abc import Hashable
from dataclasses import dataclass
from enum import Enum, auto
from typing import assert_type, override

from game_engine.contracts.communication.channels.base import FrameChannel
from game_engine.contracts.communication.clients.base import PolicyClient
from game_engine.contracts.communication.codecs.base import MessageCodec
from game_engine.contracts.environments.base import Environment
from game_engine.contracts.feedback.base import FeedbackReceiver
from game_engine.contracts.history.base import HistoryReader, HistoryStore
from game_engine.contracts.observations.base import SupportsActions
from game_engine.contracts.participants.base import Participant
from game_engine.contracts.policies.base import FeedbackPolicy, Policy
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import Decision, JointAction, SelectedAction
from game_engine.domain.feedback import PolicyFeedback
from game_engine.domain.identities import PlayerId, SessionContext
from game_engine.domain.players import PlayerPair
from game_engine.domain.transitions import Transition


class Action(Enum):
    ALPHA = auto()
    BETA = auto()


@dataclass(frozen=True)
class PublicView:
    actions: tuple[Action, ...]


@dataclass(frozen=True)
class PrivateState:
    public: PublicView
    private_note: str


class ActionProbe[ActionT: Hashable](Policy[SupportsActions[ActionT], ActionT]):
    """Test-only generic implementation declaring its observation requirement."""

    @override
    def choose(self, observation: SupportsActions[ActionT], /) -> ActionT:
        return observation.actions[0]


class DecisionProbe(Policy[PublicView, Action]):
    @override
    def choose(self, observation: PublicView, /) -> Action:
        return observation.actions[0]


class FeedbackProbe(FeedbackPolicy[PublicView, Action]):
    @override
    def choose(self, observation: PublicView, /) -> Action:
        return observation.actions[0]

    @override
    def receive(self, feedback: PolicyFeedback[PublicView, Action], /) -> None:
        pass


class ParticipantProbe(Participant[PublicView, Action]):
    @override
    def choose(self, observation: PublicView, /) -> Decision[Action]:
        return SelectedAction(observation.actions[0])


def inspect_environment(
    environment: Environment[PrivateState, PublicView, Action],
    context: SessionContext,
    actions: JointAction[Action],
) -> None:
    assert_type(environment.state, PrivateState)
    assert_type(environment.reset(context), PlayerPair[PublicView])
    assert_type(environment.observe(PlayerId.FIRST), PublicView)
    assert_type(environment.step(actions), Transition[PublicView, Action])


def inspect_history(store: HistoryStore[Transition[PublicView, Action]]) -> None:
    reader: HistoryReader[Transition[PublicView, Action]] = store
    assert_type(reader.snapshot(), tuple[Transition[PublicView, Action], ...])
    assert_type(reader.tail(2), tuple[Transition[PublicView, Action], ...])


def inspect_communication(
    client: PolicyClient[PublicView, Action],
    codec: MessageCodec[Action],
    channel: FrameChannel,
    observation: PublicView,
) -> None:
    assert_type(client.choose(observation), Action)
    channel.send(codec.encode(Action.ALPHA))
    assert_type(codec.decode(channel.receive()), Action)


view = PublicView((Action.ALPHA, Action.BETA))
policy: Policy[PublicView, Action] = DecisionProbe()
feedback_policy: FeedbackPolicy[PublicView, Action] = FeedbackProbe()
receiver: FeedbackReceiver[PolicyFeedback[PublicView, Action]] = feedback_policy
participant: Participant[PublicView, Action] = ParticipantProbe()
assert_type(policy.choose(view), Action)
assert_type(participant.choose(view), Decision[Action])

catalogue = ChoiceCatalogue((Action.ALPHA, Action.BETA))
generic_policy: Policy[SupportsActions[Action], Action] = ActionProbe[Action]()
assert_type(generic_policy.choose(catalogue), Action)
