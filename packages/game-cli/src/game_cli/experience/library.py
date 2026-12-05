"""Compatible view imports for CLI and TUI integrations."""

from game_cli.experience.policy_details import (
    PlainPolicyDetailsView as PlainPolicyDetailsView,
)
from game_cli.experience.policy_library import (
    PlainPolicyLibraryView as PlainPolicyLibraryView,
)

__all__ = ["PlainPolicyDetailsView", "PlainPolicyLibraryView"]
