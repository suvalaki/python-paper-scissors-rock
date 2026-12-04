"""A prompt-owned channel releases blocked reads when its view closes."""

from dataclasses import dataclass
from threading import Condition
from typing import override

from game_cli.contracts.base import TextInput


@dataclass(frozen=True, slots=True)
class PromptToken:
    sequence: int


@dataclass(frozen=True, slots=True)
class IdleInput:
    pass


@dataclass(frozen=True, slots=True)
class AwaitingInput:
    token: PromptToken


@dataclass(frozen=True, slots=True)
class SubmittedInput:
    text: str


@dataclass(frozen=True, slots=True)
class ClosedInput:
    pass


@dataclass(frozen=True, slots=True)
class InterruptedInput:
    pass


type InputState = (
    IdleInput | AwaitingInput | SubmittedInput | ClosedInput | InterruptedInput
)


class PromptInput(TextInput):
    def __init__(self) -> None:
        self._condition = Condition()
        self._state: InputState = IdleInput()
        self._sequence = 0

    def begin_prompt(self) -> PromptToken | None:
        with self._condition:
            if isinstance(self._state, (ClosedInput, InterruptedInput)):
                return None
            if not isinstance(self._state, IdleInput):
                raise RuntimeError("the previous prompt has not been consumed")
            self._sequence += 1
            token = PromptToken(self._sequence)
            self._state = AwaitingInput(token)
            return token

    def submit(self, token: PromptToken, text: str) -> bool:
        with self._condition:
            state = self._state
            if not isinstance(state, AwaitingInput) or state.token != token:
                return False
            self._state = SubmittedInput(text + "\n")
            self._condition.notify_all()
            return True

    @override
    def readline(self) -> str:
        with self._condition:
            if isinstance(self._state, IdleInput):
                raise RuntimeError("a read requires an active prompt")
            self._condition.wait_for(
                lambda: isinstance(
                    self._state, (SubmittedInput, ClosedInput, InterruptedInput)
                )
            )
            state = self._state
            if isinstance(state, InterruptedInput):
                raise KeyboardInterrupt
            if isinstance(state, SubmittedInput):
                self._state = IdleInput()
                return state.text
            return ""

    def close(self) -> None:
        with self._condition:
            if not isinstance(self._state, InterruptedInput):
                self._state = ClosedInput()
            self._condition.notify_all()

    def interrupt(self) -> None:
        with self._condition:
            if not isinstance(self._state, ClosedInput):
                self._state = InterruptedInput()
            self._condition.notify_all()
