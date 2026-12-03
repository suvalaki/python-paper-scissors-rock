"""Composed, typed configuration from constructor values and environment."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from python_starter.models import Message

type OutputFormat = Literal["plain", "json"]


class OutputSettings(BaseModel):
    """The closed set of renderers available at the application boundary."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    format: OutputFormat = Field(
        default="plain", description="Renderer: plain or json."
    )


class Settings(BaseSettings):
    """Render one validated message using a selected strategy."""

    model_config = SettingsConfigDict(
        env_prefix="STARTER_",
        env_nested_delimiter="__",
        extra="forbid",
        cli_kebab_case=True,
        cli_avoid_json=True,
        cli_prog_name="python-starter",
    )

    message: Message = Field(default_factory=Message)
    output: OutputSettings = Field(default_factory=OutputSettings)
