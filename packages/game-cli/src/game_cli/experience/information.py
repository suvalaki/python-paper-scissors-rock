"""Identify the actual participants before a match begins."""

from typing import override

from game_cli.experience.base import MatchInformationView
from game_cli.experience.identity import identity_text
from game_cli.experience.models import MatchInformation


class PlainMatchInformationView(MatchInformationView[str]):
    @override
    def present(self, model: MatchInformation, /) -> str:
        first = identity_text(model.participants.first)
        second = identity_text(model.participants.second)
        seed = f" Seed: {model.seed}." if model.seed is not None else ""
        return f"{model.title}\n{first} versus {second}\n{model.duration}.{seed}\n"
