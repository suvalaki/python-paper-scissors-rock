"""Injected terminal boundaries test interruption, output failure, and configuration."""

import io
import sys
from uuid import UUID

import pytest
from pydantic_settings import CliApp

from fixed_policy.settings import FixedPolicySettings
from game_cli.assembly import play_game
from game_cli.cli import main
from game_cli.commands.play import PlayCommand
from game_cli.game import STANDARD_GAME, Gesture
from game_cli.participants.human_console import HumanConsoleParticipant
from game_cli.rendering.plain import PlainRenderer
from game_cli.settings import GameSettings
from game_engine.domain.decisions import CancellationReason, CancelledDecision
from game_engine.domain.identities import PlayerId, SessionContext, SessionId
from game_engine.domain.outcomes import FailedSession
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules


class InterruptingInput:
    def readline(self) -> str:
        raise KeyboardInterrupt


class FailingOutput:
    def write(self, text: str, /) -> int:
        raise OSError("output unavailable")

    def flush(self) -> None:
        pass


def test_keyboard_interrupt_is_cancellation() -> None:
    environment = MatrixEnvironment(ZeroSumMatrixRules(STANDARD_GAME))
    environment.reset(SessionContext(SessionId(UUID(int=1))))
    human = HumanConsoleParticipant(InterruptingInput(), PlainRenderer(io.StringIO()))
    decision = human.choose(environment.observe(PlayerId.FIRST))
    assert isinstance(decision, CancelledDecision)
    assert decision.reason is CancellationReason.INTERRUPTED
    assert environment.state.completed_rounds == 0


def test_terminal_failure_returns_explicit_outcome() -> None:
    settings = PlayCommand(
        rounds=1, opponent=FixedPolicySettings[Gesture](choice=Gesture.ROCK)
    )
    report = play_game(
        settings,
        io.StringIO("paper\n"),
        FailingOutput(),
    )
    assert isinstance(report.outcome, FailedSession)
    assert report.outcome.progress.completed_rounds == 0
    assert report.diagnostics


def test_main_exit_codes_and_output(monkeypatch: pytest.MonkeyPatch) -> None:
    output = io.StringIO()
    monkeypatch.setattr(sys, "stdin", io.StringIO("paper\n"))
    monkeypatch.setattr(sys, "stdout", output)
    assert main(["play", "--rounds", "1", "fixed", "--choice", "rock"]) == 0
    assert "-> win" in output.getvalue()
    monkeypatch.setattr(sys, "stdin", InterruptingInput())
    assert main(["play", "--rounds", "1", "random"]) == 130
    monkeypatch.setattr(sys, "stdout", FailingOutput())
    monkeypatch.setattr(sys, "stderr", io.StringIO())
    assert main(["play", "random"]) == 1


def test_nested_environment_and_cli_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MATRIX_GAME_PLAY__ROUNDS", "2")
    settings = CliApp.run(GameSettings, cli_args=["play", "fixed", "--choice", "rock"])
    assert settings.play is not None and settings.play.rounds == 2
    overridden = CliApp.run(GameSettings, cli_args=["play", "--rounds", "4", "random"])
    assert overridden.play is not None and overridden.play.rounds == 4
