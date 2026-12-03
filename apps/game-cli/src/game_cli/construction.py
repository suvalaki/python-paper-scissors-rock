"""Construct one console session from explicit configuration and callback parts."""

from uuid import uuid4

from game_cli.callbacks.events import ConsoleStage, GameCallbackEvent
from game_cli.callbacks.input import ObservedInput
from game_cli.callbacks.output import ObservedOutput
from game_cli.callbacks.presentation import ObservedPresentation
from game_cli.commands.play import PlayCommand
from game_cli.contracts.base import TextInput, TextOutput
from game_cli.game import STANDARD_GAME, Gesture, Observation, Record
from game_cli.opponent import build_opponent
from game_cli.parsing.gesture import GestureInputParser
from game_cli.parsing.observed import ObservedParser
from game_cli.participants.human_console import HumanConsoleParticipant
from game_cli.rendering.plain import PlainRenderer
from game_engine.contracts.callbacks.base import Callbacks
from game_engine.contracts.middleware.base import OperationMiddleware
from game_engine.contracts.middleware.models import SessionScope
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixState
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.participants.ai import AiParticipant
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.session import SessionPlan


def construct_game(
    command: PlayCommand,
    source: TextInput,
    output: TextOutput,
    middleware: OperationMiddleware[ConsoleStage],
    callbacks: Callbacks[GameCallbackEvent] | None,
) -> SessionPlan[MatrixState[Gesture], Observation, Gesture]:
    context = SessionContext(SessionId(uuid4()), command.seed)
    scope = SessionScope(context.session)
    renderer = PlainRenderer(ObservedOutput(output, middleware, scope))
    environment = MatrixEnvironment(ZeroSumMatrixRules(STANDARD_GAME))
    human = HumanConsoleParticipant(
        ObservedInput(source, middleware, scope),
        ObservedPresentation(renderer, middleware),
        ObservedParser(GestureInputParser(), middleware),
    )
    opponent = build_opponent(command.opponent, STANDARD_GAME.catalogue, command.seed)
    ai = AiParticipant[Observation, Gesture](opponent.policy)
    return SessionPlan[MatrixState[Gesture], Observation, Gesture](
        context,
        command.rounds,
        environment,
        PlayerPair(human, ai),
        InMemoryHistory[Record],
        renderer,
        PlayerPair((), opponent.feedback),
        callbacks=callbacks,
    )
