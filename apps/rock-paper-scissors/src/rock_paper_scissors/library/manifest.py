"""Bounded TOML reads and typed path resolution have one implementation."""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from rock_paper_scissors.commands import OpponentSettings
from rock_paper_scissors.library.schemas import RpsPolicyEntry, RpsPolicyManifest
from rps_q_learning_policy.frozen_settings import RpsFrozenQLearningPolicySettings
from rps_sarsa_policy.frozen_settings import RpsFrozenSarsaPolicySettings

MAX_MANIFEST_BYTES = 1024 * 1024
type FrozenSettings = RpsFrozenSarsaPolicySettings | RpsFrozenQLearningPolicySettings


@dataclass(frozen=True, slots=True)
class ManifestDocument:
    path: Path
    content: str


def read_text(path: Path) -> str:
    with path.open("rb") as stream:
        payload = stream.read(MAX_MANIFEST_BYTES + 1)
    if len(payload) > MAX_MANIFEST_BYTES:
        raise ValueError(
            f"manifest exceeds the {MAX_MANIFEST_BYTES}-byte limit: {path}"
        )
    return payload.decode("utf-8")


def parse_manifest(content: str, origin: str) -> RpsPolicyManifest:
    if len(content.encode("utf-8")) > MAX_MANIFEST_BYTES:
        raise ValueError(f"manifest exceeds its size limit: {origin}")
    try:
        raw: object = tomllib.loads(content)
        return RpsPolicyManifest.model_validate(raw)
    except (ValueError, RecursionError) as error:
        raise ValueError(f"{origin}: {error}") from error


def resolve_entry(entry: RpsPolicyEntry, directory: Path) -> RpsPolicyEntry:
    settings = resolve_settings(entry.configuration, directory)
    return entry.model_copy(update={"configuration": settings})


def resolve_settings(settings: OpponentSettings, directory: Path) -> OpponentSettings:
    if isinstance(
        settings, (RpsFrozenSarsaPolicySettings, RpsFrozenQLearningPolicySettings)
    ):
        path = (directory / settings.path).resolve()
        return settings.model_copy(update={"path": path})
    return settings


def relative_entry(entry: RpsPolicyEntry, directory: Path) -> RpsPolicyEntry:
    settings = entry.configuration
    if (
        isinstance(
            settings, (RpsFrozenSarsaPolicySettings, RpsFrozenQLearningPolicySettings)
        )
        and settings.path.is_absolute()
    ):
        try:
            path = Path(os.path.relpath(settings.path, directory))
        except ValueError:
            path = settings.path
        return entry.model_copy(
            update={"configuration": settings.model_copy(update={"path": path})}
        )
    return entry
