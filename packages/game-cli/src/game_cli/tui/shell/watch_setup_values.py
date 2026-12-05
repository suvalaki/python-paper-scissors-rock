"""Policy-versus-policy setup additionally owns its playback pace."""

from pydantic import Field

from game_cli.tui.shell.play_setup_values import PlaySetupValues


class WatchSetupValues(PlaySetupValues):
    pace_seconds: float = Field(default=0.3, ge=0, allow_inf_nan=False)
