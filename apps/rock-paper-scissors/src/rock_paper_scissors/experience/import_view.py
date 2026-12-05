"""One import preview formatter serves CLI output and the TUI preview widget."""

from game_cli.experience.import_preview import PlainImportPreviewView
from rock_paper_scissors.library.schemas import RpsPolicyEntry


class PlainImportView(PlainImportPreviewView[RpsPolicyEntry]):
    """Bind the reusable preview formatter to the concrete policy schema."""
