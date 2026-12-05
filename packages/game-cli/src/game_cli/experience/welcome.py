"""A text welcome view can also supply content to a widget adapter."""

from typing import override

from game_cli.experience.base import WelcomeView
from game_cli.experience.models import Welcome


class PlainWelcomeView(WelcomeView[str]):
    @override
    def present(self, model: Welcome, /) -> str:
        return "\n".join((model.title, model.introduction, "", *model.actions)) + "\n"
