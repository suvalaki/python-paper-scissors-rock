"""Packaged defaults and ordered user manifests resolve identically for both UIs."""

from importlib.resources import files
from pathlib import Path
from typing import Self

from game_cli.library.catalogue import ResolvedPolicyLibrary
from game_cli.library.models import LibraryEntry, ManifestOrigin
from rock_paper_scissors.commands import OpponentSettings
from rock_paper_scissors.library.creation.documentation import description
from rock_paper_scissors.library.manifest import (
    ManifestDocument,
    parse_manifest,
    read_text,
    resolve_entry,
)
from rock_paper_scissors.library.recipes import recipe
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rps_game_definition.game import STANDARD_GAME, Gesture


class RpsPolicyLibrary(ResolvedPolicyLibrary[Gesture]):
    def __init__(
        self,
        files: tuple[Path, ...] = (),
        documents: tuple[ManifestDocument, ...] = (),
    ) -> None:
        self.files = tuple(path.resolve() for path in files)
        replacements = {
            document.path.resolve(): document.content for document in documents
        }
        definitions: dict[str, tuple[RpsPolicyEntry, ManifestOrigin]] = {}
        defaults = _defaults()
        for entry in parse_manifest(defaults, "packaged policy library").policies:
            definitions[entry.id] = (entry, ManifestOrigin("Built-in policies"))
        for path in self.files:
            content = replacements[path] if path in replacements else read_text(path)
            manifest = parse_manifest(content, str(path))
            for entry in manifest.policies:
                definitions[entry.id] = (
                    resolve_entry(entry, path.parent),
                    ManifestOrigin(str(path), path),
                )
        self._definitions = {
            identity: entry for identity, (entry, _) in definitions.items()
        }
        entries = tuple(
            _library_entry(entry, origin) for entry, origin in definitions.values()
        )
        super().__init__(STANDARD_GAME, entries)

    def settings(self, identity: str) -> OpponentSettings:
        self.entry(identity)
        return self._definitions[identity].configuration

    def definition(self, identity: str) -> RpsPolicyEntry:
        self.entry(identity)
        return self._definitions[identity]

    def reload(self) -> Self:
        return type(self)(self.files)


def _defaults() -> str:
    return (
        files("rock_paper_scissors.library")
        .joinpath("policies.toml")
        .read_text(encoding="utf-8")
    )


def _library_entry(
    entry: RpsPolicyEntry, origin: ManifestOrigin
) -> LibraryEntry[Gesture]:
    try:
        selected = recipe(entry.configuration)
    except ValueError as error:
        raise ValueError(f"{origin.label} [{entry.id}]: {error}") from error
    return LibraryEntry(
        entry.id,
        entry.label,
        description(entry.configuration.kind, entry.description),
        origin,
        selected,
    )
