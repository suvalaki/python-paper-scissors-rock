"""Validated imports share the same normal resolver as startup and selection."""

from pathlib import Path
from typing import override

from game_cli.library.base import PolicyImporter
from game_cli.library.models import ImportPreview, Invalid, Ready
from policy_support.artifacts.tables import load_catalogue_table
from policy_support.artifacts.text import TextActions
from policy_support.tabular.parameters import Algorithm
from rock_paper_scissors.library.manifest import (
    FrozenSettings,
    ManifestDocument,
    parse_manifest,
    read_text,
    resolve_entry,
)
from rock_paper_scissors.library.manifest_settings.frozen_q_learning import (
    ManifestFrozenQLearningSettings,
)
from rock_paper_scissors.library.manifest_settings.frozen_sarsa import (
    ManifestFrozenSarsaSettings,
)
from rock_paper_scissors.library.recipes import recipe
from rock_paper_scissors.library.repository import RpsPolicyLibrary
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rock_paper_scissors.library.writing import atomic_write, fingerprint, render_import
from rps_game_definition.game import STANDARD_GAME, Gesture
from rps_q_learning_policy.frozen_settings import RpsFrozenQLearningPolicySettings
from rps_sarsa_policy.frozen_settings import RpsFrozenSarsaPolicySettings


class RpsPolicyImporter(PolicyImporter[RpsPolicyEntry, RpsPolicyLibrary]):
    def __init__(self, library: RpsPolicyLibrary) -> None:
        self.library = library

    @override
    def preview_manifest(
        self, source: Path, target: Path
    ) -> ImportPreview[RpsPolicyEntry]:
        source = source.resolve()
        manifest = parse_manifest(read_text(source), str(source))
        entries = tuple(
            resolve_entry(entry, source.parent) for entry in manifest.policies
        )
        if not entries:
            raise ValueError("an import manifest must contain at least one policy")
        return self.preview_entries(entries, target)

    @override
    def preview_table(
        self, source: Path, identity: str, label: str, target: Path
    ) -> ImportPreview[RpsPolicyEntry]:
        source = source.resolve()
        artifact = load_catalogue_table(
            source, STANDARD_GAME.catalogue, TextActions[Gesture]()
        )
        if artifact.table.metadata.specification != STANDARD_GAME:
            raise ValueError(
                "saved table is incompatible with the RPS game/reward matrix"
            )
        settings: FrozenSettings
        if artifact.algorithm is Algorithm.SARSA:
            settings = ManifestFrozenSarsaSettings(path=source)
        else:
            settings = ManifestFrozenQLearningSettings(path=source)
        entry = RpsPolicyEntry(id=identity, label=label, configuration=settings)
        return self.preview_entries((entry,), target)

    def preview_entries(
        self, entries: tuple[RpsPolicyEntry, ...], target: Path
    ) -> ImportPreview[RpsPolicyEntry]:
        if not entries:
            raise ValueError("at least one policy definition is required")
        entries = tuple(resolve_entry(entry, Path.cwd()) for entry in entries)
        return self._preview(entries, target)

    def _preview(
        self, entries: tuple[RpsPolicyEntry, ...], target: Path
    ) -> ImportPreview[RpsPolicyEntry]:
        target = target.resolve()
        self._require_target(target)
        digest = fingerprint(target)
        content = render_import(target, entries)
        files = self._files(target)
        candidate = RpsPolicyLibrary(files, (ManifestDocument(target, content),))
        warnings = self._validate(entries)
        warnings = (
            *warnings,
            *(
                f"{entry.id}: a later configured manifest overrides this imported entry."
                for entry in entries
                if candidate.entry(entry.id).origin.path != target
            ),
        )
        known = {entry.id for entry in self.library.entries}
        return ImportPreview(
            target,
            entries,
            tuple(entry.id for entry in entries if entry.id not in known),
            tuple(entry.id for entry in entries if entry.id in known),
            warnings,
            content,
            digest,
        )

    def _require_target(self, target: Path) -> None:
        if target.suffix.lower() != ".toml":
            raise ValueError("the writable user manifest must have a .toml extension")
        packaged = Path(__file__).parent / "policies.toml"
        if target == packaged.resolve():
            raise ValueError("import into a user manifest, not the packaged defaults")

    def _files(self, target: Path) -> tuple[Path, ...]:
        return (
            self.library.files
            if target in self.library.files
            else (*self.library.files, target)
        )

    def _validate(self, entries: tuple[RpsPolicyEntry, ...]) -> tuple[str, ...]:
        warnings: list[str] = []
        for entry in entries:
            available = recipe(entry.configuration).inspect(STANDARD_GAME).availability
            if isinstance(available, Invalid) or (
                isinstance(
                    entry.configuration,
                    (RpsFrozenSarsaPolicySettings, RpsFrozenQLearningPolicySettings),
                )
                and not isinstance(available, Ready)
            ):
                raise ValueError(f"{entry.id}: {available.message}")
            if not isinstance(available, Ready):
                warnings.append(f"{entry.id}: {available.message}")
        return tuple(warnings)

    @override
    def apply(self, preview: ImportPreview[RpsPolicyEntry]) -> RpsPolicyLibrary:
        if fingerprint(preview.target) != preview.target_digest:
            raise ValueError("target manifest changed; validate the import again")
        checked = self._preview(preview.entries, preview.target)
        atomic_write(checked.target, checked.content, checked.target_digest)
        return RpsPolicyLibrary(self._files(checked.target))
