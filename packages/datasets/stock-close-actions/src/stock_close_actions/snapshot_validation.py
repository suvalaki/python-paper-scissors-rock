"""Price-snapshot extent, session order and knowledge boundaries are distinct checks."""

from __future__ import annotations

from typing import TYPE_CHECKING

from stock_close_actions.validation import require_utc

if TYPE_CHECKING:
    from stock_close_actions.prices import PriceSnapshot


def require_extent(snapshot: PriceSnapshot) -> None:
    require_utc(snapshot.fetched_at, "fetched_at")
    if snapshot.fetched_at < snapshot.request.as_of:
        raise ValueError("as_of must not be later than source retrieval")
    if not isinstance(snapshot.closes, tuple) or not isinstance(
        snapshot.expected_sessions, tuple
    ):
        raise ValueError("price snapshot collections must be immutable tuples")
    if (
        len(snapshot.closes) != snapshot.request.close_count
        or len(snapshot.expected_sessions) != snapshot.request.close_count
    ):
        raise ValueError("source must return the exact requested close extent")


def require_sessions(snapshot: PriceSnapshot) -> None:
    sessions = tuple(close.session for close in snapshot.closes)
    if sessions != snapshot.expected_sessions or sessions != tuple(
        sorted(set(sessions))
    ):
        raise ValueError("source has missing, duplicate or unordered sessions")
    if (
        sessions[0] != snapshot.request.start_session
        or sessions[-1] != snapshot.request.end_session
    ):
        raise ValueError("source sessions differ from requested range")


def require_availability(snapshot: PriceSnapshot) -> None:
    times = tuple(close.available_at for close in snapshot.closes)
    if times != tuple(sorted(set(times))) or times[-1] > snapshot.request.as_of:
        raise ValueError("source has unordered or incomplete price availability")
