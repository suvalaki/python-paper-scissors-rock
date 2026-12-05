"""Bound structural JSON nesting independently of interpreter recursion settings."""

from enum import Enum, auto

MAX_JSON_DEPTH = 64


class _TextState(Enum):
    CONTENT = auto()
    STRING = auto()
    ESCAPE = auto()


def require_bounded_nesting(text: str) -> None:
    state = _TextState.CONTENT
    depth = 0
    for character in text:
        if state is _TextState.ESCAPE:
            state = _TextState.STRING
        elif state is _TextState.STRING:
            if character == "\\":
                state = _TextState.ESCAPE
            elif character == '"':
                state = _TextState.CONTENT
        elif character == '"':
            state = _TextState.STRING
        else:
            depth = _depth(character, depth)


def _depth(character: str, depth: int) -> int:
    if character in "[{":
        depth += 1
        if depth > MAX_JSON_DEPTH:
            raise ValueError("artifact nesting exceeds 64 structural levels")
    elif character in "]}":
        depth -= 1
    return depth
