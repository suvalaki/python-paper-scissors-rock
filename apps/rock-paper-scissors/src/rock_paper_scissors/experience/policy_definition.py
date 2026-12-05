"""Definition metadata composes the policy-owned construction subcommands."""

from pathlib import Path

from pydantic import Field

from rock_paper_scissors.library.creation.arguments import PolicyArguments
from rock_paper_scissors.library.schemas import PolicyId, RpsPolicyEntry


class PolicyDefinition(PolicyArguments):
    id: PolicyId = Field(description="Stable name used to select this policy later.")
    label: str = Field(
        min_length=1, max_length=200, description="Display name in CLI and TUI."
    )
    description: str = Field(
        default="",
        max_length=4000,
        description="Optional personal notes; the policy explanation is supplied automatically.",
    )
    target: Path | None = Field(
        default=None,
        description="User policy file; defaults to the configured writable manifest.",
    )

    def definition(self) -> RpsPolicyEntry:
        return RpsPolicyEntry(
            id=self.id,
            label=self.label,
            description=self.description,
            configuration=self.configuration(),
        )
