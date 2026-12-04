"""The command source preserves the definition's declared action type."""

from abc import abstractmethod
from collections.abc import Hashable
from typing import Protocol

from game_cli.commands.play import PlayCommand


class CommandConfiguration[ActionT: Hashable](Protocol):
    @abstractmethod
    def configure(self, args: list[str] | None = None) -> PlayCommand[ActionT]: ...
