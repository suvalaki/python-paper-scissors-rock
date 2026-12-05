"""Policy type, construction settings, preview and persistence share one service."""

from collections.abc import Hashable
from pathlib import Path
from typing import override

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import (
    Button,
    ContentSwitcher,
    Footer,
    Header,
    Input,
    Label,
    Select,
    Static,
    TextArea,
)

from game_cli.experience.policy_creation import PlainPolicyCreationView
from game_cli.library.creation.models import PolicyCreationPreview, PolicyDraft
from game_cli.tui.shell.base import ApplicationNavigator
from game_cli.tui.shell.creation.feedback import CreationFeedback
from game_cli.tui.shell.creation.form import PolicyParameterForm


class CreatePolicyScreen[ActionT: Hashable, DefinitionT](Screen[None]):
    def __init__(self, controller: ApplicationNavigator[ActionT, DefinitionT]) -> None:
        super().__init__()
        self.controller = controller
        self.templates = controller.service.policy_creator.templates
        if not self.templates:
            raise ValueError("no policy construction templates are available")
        self.forms = {
            template.id: PolicyParameterForm(template) for template in self.templates
        }
        self.selected = self.templates[0].id
        self.preview: PolicyCreationPreview[ActionT, DefinitionT] | None = None
        self.message = CreationFeedback(
            "Choose a policy type, fill its settings, then preview before saving.",
            id="create-message",
            markup=False,
        )
        self.explanation = Static(
            self.templates[0].description, id="create-explanation", markup=False
        )
        self.preview_view = CreationFeedback("", id="create-preview", markup=False)
        self.preview_view.display = False

    @override
    def compose(self) -> ComposeResult:
        yield Header()
        with VerticalScroll(id="create-body"):
            yield Label("Policy type")
            yield Select[str](
                [(template.label, template.id) for template in self.templates],
                value=self.selected,
                allow_blank=False,
                id="policy-type",
            )
            yield self.explanation
            yield Label("Policy ID (used to select it later)")
            yield Input(placeholder="my-policy", id="create-id")
            yield Label("Display name")
            yield Input(placeholder="My configured opponent", id="create-label")
            yield Label("Optional personal description")
            yield TextArea(id="create-notes")
            yield Label("Save to user policy file")
            yield Input(str(self.controller.service.import_target), id="create-target")
            with ContentSwitcher(
                initial=f"policy-form-{self.selected}", id="policy-parameters"
            ):
                yield from self.forms.values()
            yield self.message
            yield self.preview_view
        with Horizontal(classes="actions"):
            yield Button("Preview", id="preview-policy", variant="primary")
            yield Button("Save policy", id="save-policy", disabled=True)
            yield Button("Back", id="back")
        yield Footer()

    def _invalidate(self) -> None:
        self.preview = None
        self.preview_view.update("")
        self.preview_view.display = False
        self.message.update("Settings changed. Preview again before saving.")
        self.query_one("#save-policy", Button).disabled = True

    @staticmethod
    def _scroll_feedback(widget: CreationFeedback) -> None:
        if widget.is_mounted and widget.display:
            widget.scroll_visible(top=True, animate=False, immediate=True)

    def _reveal(self, widget: CreationFeedback) -> None:
        if widget.is_mounted and widget.display:
            self.set_focus(widget, scroll_visible=False)
            # Focus styles and scrollbar geometry must settle before computing
            # the final offset; applying it immediately avoids a stale deferred scroll.
            self.call_after_refresh(self._scroll_feedback, widget)

    @on(Select.Changed, "#policy-type")
    def select_type(self, event: Select.Changed) -> None:
        if isinstance(event.value, str) and event.value in self.forms:
            self.selected = event.value
            self.query_one(ContentSwitcher).current = f"policy-form-{self.selected}"
            template = self.forms[self.selected].template
            self.explanation.update(template.description)
            self._invalidate()

    @on(Input.Changed)
    @on(Select.Changed)
    @on(TextArea.Changed)
    def changed(self) -> None:
        self._invalidate()

    @on(Button.Pressed, "#preview-policy")
    def validate(self) -> None:
        try:
            target = self.query_one("#create-target", Input).value.strip()
            if not target:
                raise ValueError("a user policy file is required")
            draft = PolicyDraft(
                self.selected,
                self.query_one("#create-id", Input).value,
                self.query_one("#create-label", Input).value,
                self.query_one("#create-notes", TextArea).text,
                self.forms[self.selected].values(),
            )
            preview = self.controller.service.policy_creator.preview(
                draft, Path(target)
            )
            self.preview = preview
            self.preview_view.display = True
            self.preview_view.update(
                PlainPolicyCreationView[ActionT, DefinitionT]().present(preview)
            )
            self.message.update(
                "Definition validated. Review its settings and any replacements, then Save policy."
            )
            self.query_one("#save-policy", Button).disabled = False
            self.call_after_refresh(self._reveal, self.preview_view)
        except (OSError, ValueError) as error:
            self._invalidate()
            self.message.update(f"Cannot create policy: {error}")
            self.call_after_refresh(self._reveal, self.message)

    @on(Button.Pressed, "#save-policy")
    def save(self) -> None:
        if self.preview is None:
            return
        try:
            self.controller.service.apply_import(self.preview.persistence)
            self.message.update(
                "Policy saved. It is now available in Policies and match setup."
            )
            self.call_after_refresh(self._reveal, self.message)
            self.preview = None
            self.query_one("#save-policy", Button).disabled = True
        except (OSError, ValueError) as error:
            self._invalidate()
            self.message.update(f"Cannot save policy: {error}")
            self.call_after_refresh(self._reveal, self.message)

    @on(Button.Pressed, "#back")
    def close(self) -> None:
        self.controller.close_page()
