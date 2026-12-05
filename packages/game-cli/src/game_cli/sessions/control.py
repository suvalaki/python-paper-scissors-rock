"""Thread-safe pacing and cancellation at the next participant boundary."""

from math import isfinite
from threading import Condition
from time import monotonic
from typing import override

from game_cli.sessions.base import RoundAllowed, RoundGate, RoundPermission
from game_cli.sessions.states import Paused, PlaybackState, Running, Stepping, Stopped
from game_engine.domain.decisions import CancellationReason, CancelledDecision


class PlaybackControl(RoundGate):
    def __init__(self, pace_seconds: float = 0.0) -> None:
        self._condition = Condition()
        self._state: PlaybackState = Running()
        self._pace = self._validated_pace(pace_seconds)
        self._next_allowed = 0.0

    @staticmethod
    def _validated_pace(value: float) -> float:
        if isinstance(value, bool) or not isfinite(value) or value < 0:
            raise ValueError("playback pace must be a finite nonnegative number")
        return value

    @property
    def state(self) -> PlaybackState:
        with self._condition:
            return self._state

    @property
    def pace_seconds(self) -> float:
        with self._condition:
            return self._pace

    def set_pace(self, seconds: float) -> None:
        pace = self._validated_pace(seconds)
        with self._condition:
            self._pace = pace
            self._next_allowed = monotonic() + pace
            self._condition.notify_all()

    def pause(self) -> None:
        self._set_state(Paused())

    def resume(self) -> None:
        self._set_state(Running())

    def _set_state(self, state: Running | Paused) -> None:
        with self._condition:
            if not isinstance(self._state, Stopped):
                self._state = state
                self._condition.notify_all()

    def step(self) -> None:
        with self._condition:
            if isinstance(self._state, Stopped):
                return
            remaining = self._state.permits if isinstance(self._state, Stepping) else 0
            self._state = Stepping(remaining + 1)
            self._condition.notify_all()

    def stop(self, reason: CancellationReason = CancellationReason.REQUESTED) -> None:
        with self._condition:
            if not isinstance(self._state, Stopped):
                self._state = Stopped(reason)
            self._condition.notify_all()

    @override
    def wait(self) -> RoundPermission:
        with self._condition:
            while True:
                state = self._state
                if isinstance(state, Stopped):
                    return CancelledDecision(state.reason)
                if isinstance(state, Stepping):
                    self._state = (
                        Paused() if state.permits == 1 else Stepping(state.permits - 1)
                    )
                    self._next_allowed = monotonic() + self._pace
                    return RoundAllowed()
                delay = self._next_allowed - monotonic()
                if isinstance(state, Running) and delay <= 0:
                    self._next_allowed = monotonic() + self._pace
                    return RoundAllowed()
                self._condition.wait(delay if isinstance(state, Running) else None)
