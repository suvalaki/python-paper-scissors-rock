"""Combined history contracts retain both capability and record type."""

from game_engine.contracts.history.base import HistoryReader, HistoryStore


def misuse(reader: HistoryReader[str], store: HistoryStore[int]) -> None:
    _missing_writer: HistoryStore[str] = reader
    store.append("wrong record type")
    _wrong_result: tuple[str, ...] = store.snapshot()
