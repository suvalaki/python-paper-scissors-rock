"""Normalize caller-supplied models while keeping raw file decoding source-free."""

from collections.abc import Mapping
from typing import TypeIs

from pydantic import TypeAdapter
from pydantic_settings import BaseSettings

from rock_paper_scissors.commands import OpponentSettings
from rock_paper_scissors.library.manifest_settings.union import (
    MANIFEST_SETTINGS_SCHEMAS,
    ManifestPolicySettings,
)

_SETTINGS = TypeAdapter[ManifestPolicySettings](ManifestPolicySettings)


def validate_configuration(value: object) -> OpponentSettings:
    if isinstance(value, BaseSettings):
        value = value.model_dump(mode="python")
    _require_declared_fields(value)
    return _SETTINGS.validate_python(value)


def _configuration_mapping(value: object) -> TypeIs[Mapping[str, object]]:
    return isinstance(value, Mapping) and all(isinstance(key, str) for key in value)


def _require_declared_fields(value: object) -> None:
    if not _configuration_mapping(value):
        return
    identity = value.get("kind")
    for schema in MANIFEST_SETTINGS_SCHEMAS:
        if schema.model_fields["kind"].default == identity:
            unknown = tuple(
                sorted(key for key in value if key not in schema.model_fields)
            )
            if unknown:
                raise ValueError(
                    f"unknown configuration fields for {identity}: {', '.join(unknown)}"
                )
            return
