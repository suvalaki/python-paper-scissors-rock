"""ManifestMirrorLastSettings preserves the policy contract with initialization-only sources."""

from mirror_last_policy.settings import MirrorLastPolicySettings
from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rps_game_definition.game import Gesture


class ManifestMirrorLastSettings(InitOnlySettings, MirrorLastPolicySettings[Gesture]):
    """Copies your previous move. It opens with rock and starts with empty memory each match; a repeating input sequence can make it predictable."""
