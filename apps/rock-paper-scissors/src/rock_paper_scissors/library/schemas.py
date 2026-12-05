"""A manifest binds declared policy configurations to stable user-facing names."""

from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from rock_paper_scissors.commands import OpponentSettings
from rock_paper_scissors.library.manifest_settings.validation import (
    validate_configuration,
)

type PolicyId = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")]


class RpsPolicyEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: PolicyId
    label: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=4000)
    configuration: Annotated[OpponentSettings, BeforeValidator(validate_configuration)]

    @field_validator("label")
    @classmethod
    def require_label(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("policy label must not be blank")
        return value


class RpsPolicyManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: Literal[1]
    policies: tuple[RpsPolicyEntry, ...] = Field(default=(), max_length=10_000)

    @field_validator("schema_version", mode="before")
    @classmethod
    def require_integer_version(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("schema_version must be an integer")
        return value

    @model_validator(mode="after")
    def unique_ids(self) -> Self:
        ids = tuple(entry.id for entry in self.policies)
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate policy IDs within one manifest")
        return self
