"""Grow the finite prefix domain only while it fits a declared capacity."""

from game_engine.domain.validation import require_count


def context_count(choice_count: int, history_length: int, capacity: int) -> int:
    require_count(choice_count, minimum=1, name="choice count")
    require_count(history_length, minimum=0, name="history length")
    if history_length >= capacity:
        raise ValueError("history space exceeds the table limits")
    if choice_count == 1:
        return history_length + 1
    count = width = 1
    base = choice_count * choice_count
    for _ in range(history_length):
        if width > (capacity - count) // base:
            raise ValueError("history space exceeds the table limits")
        width *= base
        count += width
    return count
