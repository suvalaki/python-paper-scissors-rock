"""Explicit controls validate catalogue coverage and unambiguous shortcut keys."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import override

from game_cli.interaction.base import HumanActions
from game_cli.interaction.models import HumanAction
from game_engine.domain.choices import ChoiceCatalogue

_RESERVED = {"escape", "ctrl+c", "space", "n", "q", "enter", "tab", "shift+tab"}


@dataclass(frozen=True, slots=True)
class ConfiguredHumanActions[ActionT: Hashable](HumanActions[ActionT]):
    actions: tuple[HumanAction[ActionT], ...]

    @override
    def for_catalogue(
        self, catalogue: ChoiceCatalogue[ActionT]
    ) -> tuple[HumanAction[ActionT], ...]:
        if tuple(item.action for item in self.actions) != catalogue.actions:
            raise ValueError("human controls must cover the ordered game catalogue")
        self._validate_keys()
        for item in self.actions:
            self._validate_entry(item)
        return self.actions

    def _validate_keys(self) -> None:
        keys = tuple(key.casefold() for item in self.actions for key in item.shortcuts)
        if (
            len(set(keys)) != len(keys)
            or set(keys) & _RESERVED
            or any(not key for key in keys)
        ):
            raise ValueError("human action shortcuts must be unique and not reserved")

    @staticmethod
    def _validate_entry(item: HumanAction[ActionT]) -> None:
        if (
            not item.label.strip()
            or not item.submission.strip()
            or any(c in item.submission for c in "\r\n")
        ):
            raise ValueError(
                "human actions require a label and one nonempty input line"
            )
