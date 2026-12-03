"""Codecs cannot quietly erase the message type."""

from game_engine.contracts.communication.codecs.base import MessageCodec


def misuse(codec: MessageCodec[int]) -> None:
    codec.encode("wrong message")
    _wrong_result: str = codec.decode(b"frame")
