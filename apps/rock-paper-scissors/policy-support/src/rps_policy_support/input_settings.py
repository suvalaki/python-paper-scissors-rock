"""App-owned field selection stays independent of a ticker and a tensor framework."""

from pydantic import BaseModel, ConfigDict, Field

from neural_policy_support.numeric import RequiredNumeric
from neural_policy_support.projection import ContextProjection
from neural_policy_support.tokenization import HashTokenizer


class InputSettings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    numeric_fields: tuple[str, ...] = (
        "open_return",
        "intraday_return",
        "price_range",
        "close_return",
        "volume_change",
        "elapsed_days",
    )
    text_fields: tuple[str, ...] = ("headlines",)
    window: int = Field(default=8, ge=1)
    vocabulary_size: int = Field(default=4096, ge=2)
    token_count: int = Field(default=24, ge=1)
    calendar_field: str | None = "elapsed_days"

    def projection(self) -> ContextProjection:
        return ContextProjection(
            tuple(RequiredNumeric(name) for name in self.numeric_fields),
            self.text_fields,
            self.window,
            HashTokenizer(self.vocabulary_size, self.token_count),
            self.calendar_field,
        )
