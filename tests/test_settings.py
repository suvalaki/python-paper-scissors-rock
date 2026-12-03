"""Nested configuration and composition at the application boundary."""

import pytest
from pydantic import ValidationError

from python_starter.assembly import build_renderer
from python_starter.settings import OutputSettings, Settings


def test_nested_environment_values_are_validated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("STARTER_MESSAGE__TEXT", "  from environment  ")
    monkeypatch.setenv("STARTER_OUTPUT__FORMAT", "json")
    settings = Settings()
    assert settings.message.text == "from environment"
    assert settings.output.format == "json"
    rendered = build_renderer(settings.output).render(settings.message)
    assert rendered == '{"text":"from environment"}'


def test_unknown_output_identity_is_rejected() -> None:
    with pytest.raises(ValidationError, match="literal_error"):
        OutputSettings.model_validate({"format": "xml"})


def test_blank_environment_input_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STARTER_MESSAGE__TEXT", " ")
    with pytest.raises(ValidationError, match=r"message\.text"):
        Settings()
