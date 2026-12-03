"""Exercise the real declarative parser and its configuration precedence."""

import pytest
from pydantic import ValidationError
from pydantic_settings import CliApp

from python_starter.cli import Command, main


def test_cli_uses_defaults(capsys: pytest.CaptureFixture[str]) -> None:
    CliApp.run(Command, cli_args=[])
    assert capsys.readouterr().out == "Hello, Python!\n"


def test_cli_overrides_environment_and_selects_json(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("STARTER_MESSAGE__TEXT", "environment")
    CliApp.run(
        Command,
        cli_args=["--message.text", "  CLI  ", "--output.format", "json"],
    )
    assert capsys.readouterr().out == '{"text":"CLI"}\n'


def test_entry_point_uses_process_arguments(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.argv", ["python-starter", "--message.text", "entry point"])
    main()
    assert capsys.readouterr().out == "entry point\n"


def test_cli_help_is_generated(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        CliApp.run(Command, cli_args=["--help"])
    assert exc.value.code == 0
    assert "--message.text" in capsys.readouterr().out


def test_cli_rejects_blank_input() -> None:
    with pytest.raises(ValidationError):
        CliApp.run(Command, cli_args=["--message.text", " "])


def test_cli_rejects_unsupported_format() -> None:
    with pytest.raises(ValidationError, match="literal_error"):
        CliApp.run(Command, cli_args=["--output.format", "xml"])


def test_entry_point_reports_validation_errors_without_traceback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("sys.argv", ["python-starter", "--output.format", "xml"])
    with pytest.raises(SystemExit, match="literal_error"):
        main()
