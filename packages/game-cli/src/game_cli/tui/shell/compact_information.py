"""Keep participant identities and duration without repeating the app header."""

from typing import override

from game_cli.experience.base import MatchInformationView
from game_cli.experience.identity import identity_text
from game_cli.experience.models import MatchInformation


class CompactMatchInformationView(MatchInformationView[str]):
    @override
    def present(self, model: MatchInformation, /) -> str:
        first = identity_text(model.participants.first)
        second = identity_text(model.participants.second)
        seed = f" Seed: {model.seed}." if model.seed is not None else ""
        return f"{first} versus {second}\n{model.duration}.{seed}"
