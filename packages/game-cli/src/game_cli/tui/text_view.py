"""Adapt a reusable text view to a widget without game logic."""

from typing import override

from textual.widgets import Static

from game_cli.tui.base import TuiView
from game_cli.views.base import View


class TextualView[ModelT](TuiView[ModelT, Static]):
    def __init__(self, formatter: View[ModelT, str], title: str, identity: str) -> None:
        self._formatter = formatter
        self._widget = Static("", id=identity, markup=False)
        self._widget.border_title = title

    @property
    @override
    def widget(self) -> Static:
        return self._widget

    @override
    def present(self, model: ModelT, /) -> None:
        self._widget.update(self._formatter.present(model))
