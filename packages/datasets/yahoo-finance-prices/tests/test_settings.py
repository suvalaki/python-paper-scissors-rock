"""Invalid configuration is rejected before creating library objects."""

import pytest
from pydantic import ValidationError

from yahoo_finance_prices.settings import YahooFinanceSettings


@pytest.mark.parametrize(
    "field,value",
    [
        ("timeout", True),
        ("timeout", float("inf")),
        ("timeout", 0),
        ("availability_delay_seconds", True),
        ("availability_delay_seconds", 10**100),
    ],
)
def test_durations_are_explicit_and_representable(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        YahooFinanceSettings.model_validate(
            {"calendar_name": "XNYS", "availability_delay_seconds": 0, field: value}
        )


def test_environment_settings_construct_without_download(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("YAHOO_FINANCE_CALENDAR_NAME", "XNYS")
    monkeypatch.setenv("YAHOO_FINANCE_AVAILABILITY_DELAY_SECONDS", "60")
    monkeypatch.setenv("YAHOO_FINANCE_TIMEOUT", "7.5")
    source = YahooFinanceSettings().builder().build()
    assert source.availability_delay.total_seconds() == 60
