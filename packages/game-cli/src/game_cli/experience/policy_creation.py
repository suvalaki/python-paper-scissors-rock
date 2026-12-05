"""A shared preview explains the resolved recipe and its persistence effects."""

from collections.abc import Hashable
from typing import override

from game_cli.experience.import_preview import PlainImportPreviewView
from game_cli.experience.policy_details import PlainPolicyDetailsView
from game_cli.library.creation.base import PolicyCreationView
from game_cli.library.creation.models import PolicyCreationPreview


class PlainPolicyCreationView[ActionT: Hashable, DefinitionT](
    PolicyCreationView[ActionT, DefinitionT, str]
):
    @override
    def present(self, model: PolicyCreationPreview[ActionT, DefinitionT], /) -> str:
        return (
            PlainPolicyDetailsView[ActionT]().present(model.policy)
            + "\n"
            + PlainImportPreviewView[DefinitionT]().present(model.persistence)
        )
