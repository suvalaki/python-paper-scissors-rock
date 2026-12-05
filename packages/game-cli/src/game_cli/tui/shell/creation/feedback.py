"""Focusable feedback lets keyboard users read and scroll validation results."""

from textual.widgets import Static


class CreationFeedback(Static, can_focus=True):
    pass
