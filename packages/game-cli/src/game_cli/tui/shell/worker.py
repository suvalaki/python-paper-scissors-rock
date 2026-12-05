"""A match worker retains its final report before publishing process control."""

from collections.abc import Hashable
from dataclasses import replace
from io import StringIO
from threading import Event
from typing import TYPE_CHECKING

from game_cli.experience.match import PreparedMatch
from game_cli.experience.state import MatchState
from game_cli.game import Observation, Record
from game_cli.sessions.control import PlaybackControl
from game_cli.tui.base import MessageSink
from game_cli.tui.input import PromptInput
from game_cli.tui.messages import (
    MatchCrashed,
    MatchFinished,
    MatchInterrupted,
    MatchStopped,
)
from game_cli.tui.presentation import TuiPresentationFactory
from game_cli.tui.report import SessionReport
from game_cli.tui.shell.delivery import AcknowledgedRoundSink
from game_engine.callbacks.combined import CombinedCallbacks
from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.callbacks.events import RuntimeCallbackEvent
from game_engine.domain.state import MatrixState
from game_engine.runtime.session import SessionPlan

if TYPE_CHECKING:
    from game_engine.runtime.results import RunReport


class MatchWorker[ActionT: Hashable]:
    def __init__(
        self,
        match: PreparedMatch[ActionT],
        source: PromptInput,
        control: PlaybackControl,
        state: MatchState[ActionT],
        sink: MessageSink[ActionT],
    ) -> None:
        self.match, self.source, self.control = match, source, control
        self.state, self.sink = state, sink
        self.delivery = AcknowledgedRoundSink(sink)
        self.finished = Event()
        self.report: RunReport[Record[ActionT]] | None = None
        self.capture = SessionReport[ActionT]()
        self.callbacks = CombinedCallbacks[
            RuntimeCallbackEvent[Observation[ActionT], ActionT]
        ](())

    def _prepare(
        self,
    ) -> SessionPlan[MatrixState[ActionT], Observation[ActionT], ActionT]:
        plan = self.match.build(
            self.source,
            StringIO(),
            TuiPresentationFactory[ActionT](self.source, self.delivery),
            self.control,
        )
        self.state.bind(plan.context.session)
        self.delivery.bind(plan.context.session)
        recorder = CallbackDispatcher[
            RuntimeCallbackEvent[Observation[ActionT], ActionT]
        ]((self.capture,))
        self.callbacks = CombinedCallbacks(
            (recorder,) if plan.callbacks is None else (plan.callbacks, recorder)
        )
        return replace(plan, callbacks=self.callbacks)

    def run(self) -> None:
        try:
            self.report = self._prepare().run()
            self.sink.send_game_message(MatchFinished(self.report))
        except KeyboardInterrupt:
            self._interrupted()
        except SystemExit as stopped:
            self._publish_captured()
            code = (
                stopped.code
                if isinstance(stopped.code, int)
                else int(stopped.code is not None)
            )
            self.sink.send_game_message(MatchStopped(code))
        except Exception as error:
            self.sink.send_game_message(MatchCrashed(error))
        finally:
            self.delivery.close()
            self.source.close()
            self.finished.set()

    def _interrupted(self) -> None:
        self._publish_captured()
        self.sink.send_game_message(MatchInterrupted())

    def _publish_captured(self) -> None:
        if self.capture.report is not None:
            self.report = replace(
                self.capture.report, callback_diagnostics=self.callbacks.diagnostics()
            )
            self.sink.send_game_message(MatchFinished(self.report))
