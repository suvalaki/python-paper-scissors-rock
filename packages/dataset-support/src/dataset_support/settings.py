"""Optional shared count settings, without selecting a provider or storage backend."""

from typing import Annotated

from pydantic import BeforeValidator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from dataset_support.limits import DatasetLimits


def integer_count(value: object) -> int:
    if isinstance(value, str):
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("counts must be integers")
    return value


type Count = Annotated[int, BeforeValidator(integer_count)]


class FiniteDatasetSettings(BaseSettings):
    model_config = SettingsConfigDict(
        extra="forbid", frozen=True, env_nested_delimiter="__"
    )
    record_count: Count = Field(ge=0)
    max_records: Count = Field(default=1_000_000, ge=1)

    def limits(self) -> DatasetLimits:
        return DatasetLimits(self.max_records)
