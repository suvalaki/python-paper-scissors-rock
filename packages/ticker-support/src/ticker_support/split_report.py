"""Record chronological forecast targets, feature coverage and source identity."""

from dataclasses import asdict, dataclass

from pydantic import JsonValue, TypeAdapter

_JSON_OBJECT = TypeAdapter(dict[str, JsonValue])


@dataclass(frozen=True)
class Period:
    """Inclusive first/last target date and count of next-session forecasts."""

    first: str
    last: str
    targets: int
    decisions_with_interval_news: int
    decisions_with_lookback_news: int


@dataclass(frozen=True)
class MarketSplits:
    train: Period
    validation: Period
    test: Period
    ticker: str
    flat_threshold: float
    sessions_sha256: str

    @property
    def fingerprint(self) -> str:
        return self.sessions_sha256

    def report(self) -> dict[str, JsonValue]:
        return _JSON_OBJECT.validate_python(asdict(self))
