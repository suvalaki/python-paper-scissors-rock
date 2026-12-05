"""Chronological close-direction forecasts using only previously observed sessions."""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import replace
from decimal import Decimal
from typing import TYPE_CHECKING, override

import numpy as np

from policy_training.neural.environments.base import (
    AGENT,
    FEATURES,
    NEWS_TOKENS,
    VOCAB_SIZE,
    ChoiceEnv,
    Infos,
    Observation,
    Step,
    empty_window,
)
from stock_close_actions.arithmetic import percentage_change
from stock_close_actions.bands import DirectionBand
from stock_close_actions.three_bands import ThreeBandClassifier

if TYPE_CHECKING:
    from collections.abc import Sequence

    from daily_market_news.models import MarketSession


def _headline_tokens(session: MarketSession) -> list[int]:
    """Keep the latest words in chronological headline order; zero is padding."""
    # Sessions order their headlines by (availability time, canonical URL).
    words = [
        word
        for article in session.news
        for word in re.findall(r"[^\W_]+", article.title.casefold())
    ]
    return [
        1
        + int.from_bytes(hashlib.blake2s(word.encode(), digest_size=4).digest(), "big")
        % (VOCAB_SIZE - 1)
        for word in words[-NEWS_TOKENS:]
    ]


class MarketEnv(ChoiceEnv):
    """Predict the next observed close from completed sessions, including cutoff-aligned news.

    start and stop bound forecast targets, so evaluation can use known pre-split
    history while scoring only targets inside its own interval. A step cannot
    change the historical path.
    """

    def __init__(
        self,
        sessions: Sequence[MarketSession],
        start: int,
        stop: int,
        window: int = 8,
        flat_threshold: float = 0.005,
    ) -> None:
        super().__init__(window, "ticker_direction_v0")
        if not 1 <= start < stop <= len(sessions):
            raise ValueError(
                "target range must satisfy 1 <= start < stop <= session count"
            )
        self._start_index, self._stop, self._index = start, stop, start
        self._sessions = tuple(sessions[:stop])
        self._flat_threshold = flat_threshold
        self._classifier = ThreeBandClassifier(Decimal(str(flat_threshold)) * 100)
        self._prices = np.empty((stop, FEATURES), dtype=np.float32)
        self._tokens = np.zeros((stop, NEWS_TOKENS), dtype=np.int64)
        for i, session in enumerate(self._sessions):
            previous = self._sessions[max(0, i - 1)]
            gap = (session.date - previous.date).days
            if i and gap <= 0:
                raise ValueError("sessions must be strictly chronological")
            self._prices[i] = (
                math.log(session.open / previous.close) if i else 0.0,
                math.log(session.close / session.open),
                math.log(session.high / session.low),
                math.log(session.close / previous.close),
                math.log1p(session.volume) - math.log1p(previous.volume),
                gap,
            )
            tokens = _headline_tokens(session)
            self._tokens[i, : len(tokens)] = tokens

    def _view(self) -> Observation:
        begin = max(0, self._index - self.window)
        length = self._index - begin
        obs = empty_window(self.window)
        obs["numeric"][-length:] = self._prices[begin : self._index]
        obs["mask"][-length:] = 1
        obs["news"][-length:] = self._tokens[begin : self._index]
        return obs

    @override
    def _start(self, seed: int | None) -> Observation:
        self._index = self._start_index
        return self._view()

    def _target(self, index: int) -> int:
        current = self._sessions[index]
        previous = self._sessions[index - 1]
        pct = percentage_change(
            Decimal(str(previous.close)), Decimal(str(current.close))
        )
        return tuple(DirectionBand).index(self._classifier.classify(pct))

    @override
    def reset(
        self, seed: int | None = None, options: dict[str, object] | None = None
    ) -> tuple[dict[str, Observation], Infos]:
        observations, info = super().reset(seed, options)
        if self._index >= 2:
            info[AGENT]["previous_target"] = self._target(self._index - 1)
        return observations, info

    @override
    def _advance(self, action: int) -> Step:
        current = self._sessions[self._index]
        target = self._target(self._index)
        self._index += 1
        return self._result(
            self._view(),
            1.0 if target == action else -1.0,
            target,
            current.date.isoformat(),
            terminated=self._index == self._stop,
            truncated=False,
        )

    @override
    def close(self) -> None:
        self.agents = []


def without_news(env: MarketEnv) -> MarketEnv:
    """Create an independent replay of the same target interval with empty headlines."""
    return MarketEnv(
        tuple(replace(session, news=()) for session in env._sessions),
        env._start_index,
        env._stop,
        env.window,
        env._flat_threshold,
    )
