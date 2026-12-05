"""Screen presentation settings are separate from match and policy settings."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class TuiSettings(BaseSettings):
    model_config = SettingsConfigDict(frozen=True, env_prefix="MATRIX_TUI_")
    history_limit: int = Field(default=200, gt=0, strict=True)
