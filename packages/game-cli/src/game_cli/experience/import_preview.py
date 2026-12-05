"""Import previews have one text formatter for CLI and widget presentations."""

from typing import override

from game_cli.experience.base import ImportPreviewView
from game_cli.library.models import ImportPreview


class PlainImportPreviewView[DefinitionT](ImportPreviewView[DefinitionT, str]):
    @override
    def present(self, model: ImportPreview[DefinitionT], /) -> str:
        lines = [
            f"Import target: {model.target}",
            "Add: " + (", ".join(model.added) or "none"),
            "Replace: " + (", ".join(model.replaced) or "none"),
        ]
        lines.extend(f"Warning: {warning}" for warning in model.warnings)
        return "\n".join(lines) + "\n"
