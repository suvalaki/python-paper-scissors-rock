"""Application stages extend the engine's driver events without revealing input."""

import io
from typing import override

import pytest

import rock_paper_scissors.cli as cli
from game_engine.callbacks.dispatcher import CallbackDispatcher
from game_engine.callbacks.events import (
    OperationFailed,
    OperationFinished,
    OperationStarted,
    RoundCommitted,
    SessionEnded,
)
from game_engine.contracts.callbacks.base import Callback
from game_engine.contracts.middleware.models import RuntimeStage
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.callbacks import ConsoleStage, GameCallbackEvent


class EventCollector(Callback[GameCallbackEvent]):
    def __init__(self) -> None:
        self.events: list[GameCallbackEvent] = []

    @override
    def on_event(self, event: GameCallbackEvent, /) -> None:
        self.events.append(event)


def test_app_callbacks_preserve_transcript_and_publish_all_stages() -> None:
    args = ["play", "--rounds", "1", "fixed", "--choice", "rock"]
    plain = GameApplication()
    expected_output = io.StringIO()
    plain.play(
        plain.configure(args), io.StringIO("private invalid\npaper\n"), expected_output
    )
    events = EventCollector()
    app = GameApplication(CallbackDispatcher[GameCallbackEvent]((events,)))
    output = io.StringIO()
    report = app.play(
        app.configure(args), io.StringIO("private invalid\npaper\n"), output
    )
    assert report.outcome.progress.completed_rounds == 1
    assert output.getvalue() == expected_output.getvalue()
    started = [event for event in events.events if isinstance(event, OperationStarted)]
    stages = {event.invocation.stage for event in started}
    assert set(ConsoleStage) <= stages
    assert RuntimeStage.SESSION in stages
    assert (
        sum(event.invocation.stage is ConsoleStage.HUMAN_WAIT for event in started) == 2
    )
    assert (
        sum(
            event.invocation.stage is ConsoleStage.INPUT_VALIDATION for event in started
        )
        == 2
    )
    assert sum(isinstance(event, RoundCommitted) for event in events.events) == 1
    assert sum(isinstance(event, SessionEnded) for event in events.events) == 1
    assert not any(isinstance(event, OperationFailed) for event in events.events)
    finished = {
        event.invocation
        for event in events.events
        if isinstance(event, OperationFinished)
    }
    assert all(event.invocation in finished for event in started)
    assert all("private invalid" not in repr(event) for event in started)


def test_configuration_failure_has_a_matching_failed_event() -> None:
    events = EventCollector()
    app = GameApplication(CallbackDispatcher[GameCallbackEvent]((events,)))
    with pytest.raises(ValueError):
        app.configure(["play", "--rounds", "0", "random"])
    assert len(events.events) == 2
    started, failed = events.events
    assert isinstance(started, OperationStarted)
    assert isinstance(failed, OperationFailed)
    assert started.invocation == failed.invocation
    assert failed.invocation.stage is ConsoleStage.CONFIGURATION


def test_cli_executes_through_the_application(monkeypatch: pytest.MonkeyPatch) -> None:
    events = EventCollector()
    app = GameApplication(CallbackDispatcher[GameCallbackEvent]((events,)))
    monkeypatch.setattr(cli, "GameApplication", lambda: app)
    monkeypatch.setattr(cli.sys, "stdin", io.StringIO("paper\n"))
    monkeypatch.setattr(cli.sys, "stdout", io.StringIO())
    assert cli.main(["play", "--rounds", "1", "fixed", "--choice", "rock"]) == 0
    stages = {
        event.invocation.stage
        for event in events.events
        if isinstance(event, OperationStarted)
    }
    assert ConsoleStage.CONFIGURATION in stages and ConsoleStage.ASSEMBLY in stages
    assert RuntimeStage.SESSION in stages


class InterruptWait(Callback[GameCallbackEvent]):
    @override
    def on_event(self, event: GameCallbackEvent, /) -> None:
        if (
            isinstance(event, OperationStarted)
            and event.invocation.stage is ConsoleStage.HUMAN_WAIT
        ):
            raise KeyboardInterrupt


def test_callback_interrupt_is_not_swallowed_by_human_input() -> None:
    events = EventCollector()
    app = GameApplication(
        CallbackDispatcher[GameCallbackEvent]((InterruptWait(), events))
    )
    command = app.configure(["play", "--rounds", "1", "random"])
    with pytest.raises(KeyboardInterrupt):
        app.play(command, io.StringIO("paper\n"), io.StringIO())
    assert any(
        isinstance(event, OperationFailed)
        and event.invocation.stage is ConsoleStage.HUMAN_WAIT
        for event in events.events
    )
