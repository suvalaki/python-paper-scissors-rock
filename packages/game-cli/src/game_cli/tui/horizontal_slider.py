"""A focusable horizontal slider uses public keyboard and mouse-capture APIs."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from rich.text import Text
from textual.binding import Binding, BindingType
from textual.message import Message
from textual.widget import Widget

if TYPE_CHECKING:
    from textual import events

    from game_cli.tui.slider_base import SliderScale


class HorizontalSlider(Widget, can_focus=True):
    DEFAULT_CSS = """
    HorizontalSlider { width: 1fr; min-width: 12; height: 1; margin: 1 0; }
    HorizontalSlider:focus { background: #1e293b; text-style: bold; }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("left", "decrease", "Decrease", show=False),
        Binding("right", "increase", "Increase", show=False),
        Binding("home", "minimum", "Minimum", show=False),
        Binding("end", "maximum", "Maximum", show=False),
    ]

    class Changed(Message):
        def __init__(self, slider: HorizontalSlider, value: float) -> None:
            super().__init__()
            self.slider, self.value = slider, value

        @property
        @override
        def control(self) -> HorizontalSlider:
            return self.slider

    class Selected(Message):
        """A deliberate user selection, including the currently selected endpoint."""

        def __init__(self, slider: HorizontalSlider, value: float) -> None:
            super().__init__()
            self.slider, self.value = slider, value

        @property
        @override
        def control(self) -> HorizontalSlider:
            return self.slider

    def __init__(
        self, scale: SliderScale, value: float, *, id: str | None = None
    ) -> None:
        super().__init__(id=id)
        self.scale = scale
        self._source_value = value
        self._value = scale.clamp(value)
        self.tooltip = "Left/Right: one step. Home/End: range limits. Drag to adjust."

    @property
    def value(self) -> float:
        return self._value

    def set_value(self, value: float) -> None:
        """Synchronize silently; values beyond the range are visibly indicated."""
        self._value = self.scale.clamp(value)
        self._source_value = value
        self.refresh()

    def _change(self, value: float) -> None:
        if self.disabled:
            return
        selected = self.scale.quantize(value)
        if selected != self._source_value:
            self.set_value(selected)
            self.post_message(self.Changed(self, selected))
        self.post_message(self.Selected(self, selected))

    def action_decrease(self) -> None:
        self._change(self.scale.nudge(self.value, -1))

    def action_increase(self) -> None:
        self._change(self.scale.nudge(self.value, 1))

    def action_minimum(self) -> None:
        self._change(self.scale.minimum)

    def action_maximum(self) -> None:
        self._change(self.scale.maximum)

    @property
    def range_label(self) -> str:
        if self._source_value < self.scale.minimum:
            return f"<{self.scale.minimum:g}"
        prefix = ">" if self._source_value > self.scale.maximum else ""
        return f"{prefix}{self.scale.maximum:g}"

    @property
    def track_width(self) -> int:
        label_width = max(
            len(f"<{self.scale.minimum:g}"), len(f">{self.scale.maximum:g}")
        )
        width = max(3, self.content_size.width - label_width - 1)
        return width if width % 2 else width - 1

    @override
    def render(self) -> Text:
        fraction = self.scale.fraction(self.value)
        position = round(fraction * (self.track_width - 1))
        line = Text("━" * self.track_width, style="#64748b")
        line.stylize("#67e8f9", 0, position + 1)
        line = line[:position] + Text("●", style="#f8fafc") + line[position + 1 :]
        line.append(f" {self.range_label}", style="#cbd5e1")
        return line

    def _select_mouse(self, event: events.MouseEvent) -> None:
        offset = event.get_content_offset_capture(self)
        self._change(self.scale.at_fraction(offset.x / (self.track_width - 1)))

    def on_mouse_down(self, event: events.MouseDown) -> None:
        if event.button == 1 and not self.disabled:
            event.stop()
            self.focus()
            self.capture_mouse()
            self._select_mouse(event)

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if self.app.mouse_captured is self:
            event.stop()
            self._select_mouse(event)

    def on_mouse_up(self, event: events.MouseUp) -> None:
        if self.app.mouse_captured is self:
            event.stop()
            self._select_mouse(event)
            self.release_mouse()

    def on_unmount(self) -> None:
        if self.app.mouse_captured is self:
            self.release_mouse()

    def on_hide(self) -> None:
        if self.app.mouse_captured is self:
            self.release_mouse()
