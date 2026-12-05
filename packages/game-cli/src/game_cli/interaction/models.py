"""A clickable action retains its domain identity and declared parser submission."""

from collections.abc import Hashable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class HumanAction[ActionT: Hashable]:
    action: ActionT
    label: str
    submission: str
    shortcuts: tuple[str, ...]
