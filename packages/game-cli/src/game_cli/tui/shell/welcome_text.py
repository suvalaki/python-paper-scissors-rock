"""A compact welcome leaves the TUI's actions to its visible buttons."""

from typing import override

from game_cli.experience.base import WelcomeView
from game_cli.experience.models import Welcome


class CompactWelcomeView(WelcomeView[str]):
    @override
    def present(self, model: Welcome, /) -> str:
        return f"{model.title}\n{model.introduction}"
