"""Resources have one session owner and are closed once by identity."""

from enum import Enum, auto

from game_engine.contracts.lifecycle.base import SessionResource


class OwnershipState(Enum):
    READY = auto()
    CLAIMED = auto()
    RELEASED = auto()


class ResourceOwnership:
    def __init__(self, resources: tuple[SessionResource, ...]) -> None:
        self._resources = tuple(
            {id(resource): resource for resource in resources}.values()
        )
        self._state = OwnershipState.READY

    def claim(self) -> tuple[SessionResource, ...]:
        if self._state is OwnershipState.CLAIMED:
            raise RuntimeError("this session plan is already running")
        if not self._resources:
            self._state = OwnershipState.CLAIMED
            return ()
        if self._state is not OwnershipState.READY:
            raise RuntimeError("a session owning resources can only run once")
        self._state = OwnershipState.CLAIMED
        return self._resources

    def release(self) -> None:
        self._state = (
            OwnershipState.RELEASED if self._resources else OwnershipState.READY
        )
