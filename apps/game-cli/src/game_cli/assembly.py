"""Assemble typed gameplay components at the application's outer boundary."""

from uuid import uuid4

from game_cli.contracts.base import OpponentConfiguration, TextInput, TextOutput
from game_cli.game import STANDARD_GAME, Gesture, Observation, Record
from game_cli.participants.human_console import HumanConsoleParticipant
from game_cli.rendering.plain import PlainRenderer
from game_cli.settings import PlayCommand
from game_engine.domain.identities import SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.state import MatrixState
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.history.memory import InMemoryHistory
from game_engine.participants.ai import AiParticipant
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from game_engine.runtime.results import RunReport
from game_engine.runtime.session import SessionPlan


def build_game(
    settings: PlayCommand,
    opponent: OpponentConfiguration[Gesture],
    source: TextInput,
    output: TextOutput,
) -> SessionPlan[MatrixState[Gesture], Observation, Gesture]:
    renderer = PlainRenderer(output)
    environment = MatrixEnvironment(ZeroSumMatrixRules(STANDARD_GAME))
    human = HumanConsoleParticipant(source, renderer)
    ai = AiParticipant[Observation, Gesture](
        opponent.build(STANDARD_GAME.catalogue, settings.seed)
    )
    return SessionPlan[MatrixState[Gesture], Observation, Gesture](
        SessionContext(SessionId(uuid4()), settings.seed),
        settings.rounds,
        environment,
        PlayerPair(human, ai),
        InMemoryHistory[Record],
        renderer,
        PlayerPair((), ()),
    )


def play_game(
    settings: PlayCommand,
    opponent: OpponentConfiguration[Gesture],
    source: TextInput,
    output: TextOutput,
) -> RunReport[Record]:
    return build_game(settings, opponent, source, output).run()
