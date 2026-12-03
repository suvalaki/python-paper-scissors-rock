"""Immutable, player-relative completed histories supplied to a pure encoder."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class JointMove[ActionT]:
    own: ActionT
    opponent: ActionT


@dataclass(frozen=True, slots=True)
class JointHistory[ActionT]:
    moves: tuple[JointMove[ActionT], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.moves, tuple):
            raise TypeError("joint history must be an immutable tuple")
