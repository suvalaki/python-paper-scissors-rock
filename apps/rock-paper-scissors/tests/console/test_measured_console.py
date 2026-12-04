"""A timing callback observes ordinary app assembly without component decorators."""

import io
from typing import override

from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.contracts.middleware.models import (
    Invocation,
    PlayerScope,
    RuntimeStage,
)
from game_engine.domain.identities import PlayerId
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.base import StageLabeler
from game_engine.measurement.callback import TimingCallback
from game_engine.measurement.clock import SystemClock
from game_engine.measurement.samples import Operation
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.callbacks import ConsoleStage, GameCallbackEvent

_CONSOLE_LABELS: dict[ConsoleStage | RuntimeStage, Operation] = {
    ConsoleStage.CONFIGURATION: Operation.CONFIGURATION,
    ConsoleStage.ASSEMBLY: Operation.ASSEMBLY,
    ConsoleStage.PROMPT: Operation.PROMPT,
    ConsoleStage.HUMAN_WAIT: Operation.HUMAN_WAIT,
    ConsoleStage.INPUT_VALIDATION: Operation.INPUT_VALIDATION,
    ConsoleStage.OUTPUT: Operation.OUTPUT,
}


class ConsoleTestLabeler(StageLabeler[RuntimeStage | ConsoleStage]):
    @override
    def label(
        self, invocation: Invocation[RuntimeStage | ConsoleStage], /
    ) -> Operation | None:
        if invocation.stage is RuntimeStage.DECISION:
            assert isinstance(invocation.scope, PlayerScope)
            return (
                Operation.HUMAN_DECISION
                if invocation.scope.player is PlayerId.FIRST
                else Operation.POLICY_DECISION
            )
        return _CONSOLE_LABELS.get(invocation.stage)


def test_measured_console_matches_normal_output() -> None:
    args = ["play", "--rounds", "3", "--seed", "42", "random"]
    app = GameApplication()
    settings = app.configure(args)
    direct_output, measured_output = io.StringIO(), io.StringIO()
    direct = app.play(
        settings,
        io.StringIO("rock\npaper\nscissors\n"),
        direct_output,
    )
    timings = BoundedTimings(2)
    timing = TimingCallback(SystemClock(), timings, ConsoleTestLabeler())
    callbacks = CallbackDispatcher[GameCallbackEvent]((timing,))
    observed = GameApplication(callbacks)
    result = observed.play(
        observed.configure(args),
        io.StringIO("rock\npaper\nscissors\n"),
        measured_output,
    )
    assert (
        result.outcome.progress.completed_rounds
        == direct.outcome.progress.completed_rounds
        == 3
    )
    assert measured_output.getvalue() == direct_output.getvalue()
    by_operation = {item.operation: item for item in timings.snapshot()}
    assert by_operation[Operation.HUMAN_WAIT].count == 3
    assert by_operation[Operation.POLICY_DECISION].count == 3
    assert by_operation[Operation.OUTPUT].count > 3
    assert by_operation[Operation.CONFIGURATION].count == 1
    assert by_operation[Operation.ASSEMBLY].count == 1
    assert by_operation[Operation.PROMPT].count == 3
    assert by_operation[Operation.INPUT_VALIDATION].count == 3
    assert timing.pending_count == 0
    assert callbacks.diagnostics().total_failures == 0
