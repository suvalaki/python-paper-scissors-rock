"""A rejected input is distinct from a selected action or cancellation."""

from dataclasses import dataclass

from game_engine.domain.decisions import Decision


@dataclass(frozen=True, slots=True)
class RejectedInput:
    """The participant should prompt again without advancing the round."""


type ParsedInput[ActionT] = Decision[ActionT] | RejectedInput
