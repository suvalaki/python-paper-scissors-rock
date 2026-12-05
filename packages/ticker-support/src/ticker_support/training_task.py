"""Bind point-in-time ticker data, forecast rewards and chronological target ranges."""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from functools import partial
from typing import TYPE_CHECKING

from policy_training.neural.tasks import Experiment

from .environment import MarketEnv, without_news
from .split_report import MarketSplits, Period

if TYPE_CHECKING:
    from collections.abc import Sequence

    from daily_market_news.models import MarketSession

WINDOW = 8
FLAT_THRESHOLD = 0.005


def _period(sessions: Sequence[MarketSession], start: int, stop: int) -> Period:
    return Period(
        sessions[start].date.isoformat(),
        sessions[stop - 1].date.isoformat(),
        stop - start,
        sum(bool(sessions[i - 1].news) for i in range(start, stop)),
        sum(
            any(row.news for row in sessions[max(0, i - WINDOW) : i])
            for i in range(start, stop)
        ),
    )


def news_experiment(sessions: Sequence[MarketSession], ticker: str) -> Experiment:
    """Score one ticker chronologically and repeat the test period with news hidden."""
    sessions = tuple(sessions)
    if not ticker.strip():
        raise ValueError("ticker must not be blank")
    # One preceding close is needed to define the very first target.
    count = len(sessions) - 1
    end_train = 1 + count * 7 // 10
    end_valid = 1 + count * 85 // 100
    train_period, validation, test = (
        (1, end_train),
        (end_train, end_valid),
        (end_valid, len(sessions)),
    )
    if min(stop - start for start, stop in (train_period, validation, test)) < 1:
        raise ValueError("sessions must provide at least one target in every split")
    make = partial(MarketEnv, sessions, window=WINDOW, flat_threshold=FLAT_THRESHOLD)
    digest = hashlib.sha256()
    for row in sessions:
        payload = [
            row.date.isoformat(),
            row.open,
            row.high,
            row.low,
            row.close,
            row.volume,
            [
                (article.available_at.isoformat(), article.title, article.url)
                for article in row.news
            ],
        ]
        digest.update(
            json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
            + b"\n"
        )
    splits = MarketSplits(
        _period(sessions, *train_period),
        _period(sessions, *validation),
        _period(sessions, *test),
        ticker,
        FLAT_THRESHOLD,
        digest.hexdigest(),
    )
    return Experiment(
        partial(make, *train_period),
        partial(make, *validation),
        partial(make, *test),
        splits=splits,
        ablation_test=lambda: without_news(make(*test)),
    )


def numeric_experiment(sessions: Sequence[MarketSession], ticker: str) -> Experiment:
    """Use identical splits without evaluating a news ablation for numeric-only models."""
    return replace(news_experiment(sessions, ticker), ablation_test=None)
