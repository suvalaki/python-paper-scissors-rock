"""Named construction uses the same validation, preview and atomic writer as import."""

from pathlib import Path
from typing import override

from game_cli.library.catalogue import ResolvedPolicyLibrary
from game_cli.library.creation.base import PolicyCreator
from game_cli.library.creation.models import (
    PolicyCreationPreview,
    PolicyDraft,
    PolicyTemplate,
)
from game_cli.library.creation.values import parameter_values
from game_cli.library.models import LibraryEntry, ManifestOrigin
from rock_paper_scissors.library.creation.documentation import POLICIES, description
from rock_paper_scissors.library.creation.identity import PolicyKind
from rock_paper_scissors.library.creation.schema import templates
from rock_paper_scissors.library.importer import RpsPolicyImporter
from rock_paper_scissors.library.manifest import resolve_entry
from rock_paper_scissors.library.manifest_settings.validation import (
    validate_configuration,
)
from rock_paper_scissors.library.recipes import recipe
from rock_paper_scissors.library.repository import RpsPolicyLibrary
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rps_game_definition.game import STANDARD_GAME, Gesture


class RpsPolicyCreator(PolicyCreator[Gesture, RpsPolicyEntry]):
    def __init__(self, library: RpsPolicyLibrary) -> None:
        self.library = library

    @property
    @override
    def templates(self) -> tuple[PolicyTemplate, ...]:
        return templates()

    @override
    def preview(
        self, draft: PolicyDraft, target: Path
    ) -> PolicyCreationPreview[Gesture, RpsPolicyEntry]:
        kind = PolicyKind(draft.template)
        template = next(item for item in self.templates if item.id == kind.value)
        values: dict[str, object] = {
            "kind": kind.value,
            **parameter_values(draft, template),
        }
        entry = RpsPolicyEntry(
            id=draft.id,
            label=draft.label,
            description=draft.description,
            configuration=validate_configuration(values),
        )
        return self.preview_entry(entry, target)

    def preview_entry(
        self, entry: RpsPolicyEntry, target: Path
    ) -> PolicyCreationPreview[Gesture, RpsPolicyEntry]:
        if not entry.description.strip():
            entry = entry.model_copy(
                update={
                    "description": POLICIES[
                        PolicyKind(entry.configuration.kind)
                    ].description
                }
            )
        entry = resolve_entry(entry, Path.cwd())
        preview = RpsPolicyImporter(self.library).preview_entries((entry,), target)
        origin = ManifestOrigin(str(preview.target), preview.target)
        resolved = LibraryEntry(
            entry.id,
            entry.label,
            description(entry.configuration.kind, entry.description),
            origin,
            recipe(entry.configuration),
        )
        policy = ResolvedPolicyLibrary(STANDARD_GAME, (resolved,)).describe(entry.id)
        return PolicyCreationPreview(policy, preview)
