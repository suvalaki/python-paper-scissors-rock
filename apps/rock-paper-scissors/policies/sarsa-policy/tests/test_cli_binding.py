"""Concrete policy settings compose with the game console and retain feedback."""

from io import StringIO

from game_engine.domain.outcomes import CompletedSession
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.assembly import play_game
from rock_paper_scissors.commands import PlayCommand
from rps_sarsa_policy.settings import RpsSarsaPolicySettings


def test_cli_opponent_serialization_and_feedback_registration() -> None:
    settings = RpsSarsaPolicySettings(history=1, seed=17)
    command = PlayCommand(rounds=3, opponent=settings)
    restored = PlayCommand.model_validate_json(command.model_dump_json())
    assert isinstance(restored.opponent, RpsSarsaPolicySettings)
    configured = GameApplication().configure(
        ["play", "--rounds", "3", "sarsa", "--seed", "17"]
    )
    assert configured.opponent == settings
    output = StringIO()
    result = play_game(restored, StringIO("paper\npaper\npaper\n"), output)
    assert isinstance(result.outcome, CompletedSession), result.diagnostics
    assert result.outcome.progress.completed_rounds == 3
    assert "Final score" in output.getvalue()
