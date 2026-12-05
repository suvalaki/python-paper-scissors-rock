"""Explicit user manifests layer over the packaged policy definitions."""

from pathlib import Path
from typing import Self

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from policy_support.settings.counts import Count


class LibraryConfiguration(BaseSettings):
    """Shared CLI/TUI manifests and display history. Root options precede the command."""

    model_config = SettingsConfigDict(
        env_prefix="RPS_LIBRARY_",
        env_nested_delimiter="__",
        extra="forbid",
        frozen=True,
    )
    files: tuple[Path, ...] = Field(
        default=(),
        description="Additional TOML manifests in loading order. Later IDs replace earlier definitions. Accepts a JSON array of paths.",
    )
    user_file: Path = Field(
        default=Path("policies.local.toml"),
        description="Writable user manifest, read at startup if present. Create/import write here unless --target is supplied.",
    )
    history_limit: Count = Field(
        default=200,
        ge=1,
        le=100_000,
        description="Completed rounds retained for display; 1 to 100000. Lifetime statistics still include all rounds.",
    )

    def with_manifest(self, manifest: Path | None) -> Self:
        if manifest is None:
            return self
        path = manifest.resolve()
        files = tuple(source for source in self.resolved_files() if source != path)
        return self.model_copy(update={"files": (*files, path)})

    def resolved_files(self) -> tuple[Path, ...]:
        user = self.user_file.resolve()
        files = tuple(path.resolve() for path in self.files)
        return (*files, user) if user.exists() and user not in files else files
