"""Construct one matrix session from explicit game and presentation components."""

from collections.abc import Hashable
from uuid import uuid4

from game_cli.callbacks.events import ConsoleStage, GameCallbackEvent
from game_cli.callbacks.input import ObservedInput
from game_cli.callbacks.output import ObservedOutput
from game_cli.callbacks.presentation import ObservedPresentation
from game_cli.commands.play import PlayCommand
from game_cli.contracts.base import TextInput, TextOutput
from game_cli.definition import MatrixConsoleDefinition
from game_cli.game import Observation, Record
from game_cli.parsing.observed import ObservedParser
from game_cli.participants.human_console import HumanConsoleParticipant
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


def construct_game[ActionT: Hashable](
    definition: MatrixConsoleDefinition[ActionT],
    command: PlayCommand[ActionT],
    source: TextInput,
    output: TextOutput,
    middleware: OperationMiddleware[ConsoleStage],
    callbacks: Callbacks[GameCallbackEvent[ActionT]] | None,
) -> SessionPlan[MatrixState[ActionT], Observation[ActionT], ActionT]:
    context = SessionContext(SessionId(uuid4()), command.seed)
    scope = SessionScope(context.session)
    renderer = definition.presentation.build(ObservedOutput(output, middleware, scope))
    human = HumanConsoleParticipant(
        ObservedInput(source, middleware, scope),
        ObservedPresentation(renderer, middleware),
        ObservedParser(definition.parser, middleware),
    )
    opponent = command.build_opponent(definition.specification.catalogue, command.seed)
    ai = AiParticipant[Observation[ActionT], ActionT](opponent.policy)
    return SessionPlan[MatrixState[ActionT], Observation[ActionT], ActionT](
        context,
        command.rounds,
        MatrixEnvironment(ZeroSumMatrixRules(definition.specification)),
        PlayerPair(human, ai),
        InMemoryHistory[Record[ActionT]],
        renderer,
        PlayerPair((), opponent.feedback),
        callbacks=callbacks,
    )
