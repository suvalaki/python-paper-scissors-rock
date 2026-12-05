"""Concrete applications supply typed policy construction and preview services."""

from collections.abc import Hashable
from pathlib import Path
from typing import Protocol

from game_cli.library.creation.models import (
    PolicyCreationPreview,
    PolicyDraft,
    PolicyTemplate,
)
from game_cli.views.base import View


class PolicyCreator[ActionT: Hashable, DefinitionT](Protocol):
    @property
    def templates(self) -> tuple[PolicyTemplate, ...]: ...
    def preview(
        self, draft: PolicyDraft, target: Path
    ) -> PolicyCreationPreview[ActionT, DefinitionT]: ...


class PolicyCreationView[ActionT: Hashable, DefinitionT, ResultT](
    View[PolicyCreationPreview[ActionT, DefinitionT], ResultT], Protocol
):
    pass
