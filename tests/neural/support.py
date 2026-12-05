"""Assemble the generic recorded adapter from a typed source fixture."""

from decimal import Decimal

from daily_market_news.models import MarketSession
from dataset_support.features import ContextObservation
from game_pettingzoo.prediction.accuracy import AccuracyRule
from game_pettingzoo.prediction.encoding import ArrayProjection
from game_pettingzoo.prediction.recorded import RecordedPredictionEnv
from market_direction_examples.builder import MarketExamplesBuilder
from rps_policy_support.input_settings import InputSettings
from stock_close_actions.bands import DirectionBand


def market_environment(
    sessions: tuple[MarketSession, ...],
    start: int,
    stop: int,
    window: int = 8,
    flat_threshold: float = 0.005,
) -> RecordedPredictionEnv[ContextObservation, DirectionBand]:
    dataset = MarketExamplesBuilder(
        sessions[:stop], "EXAMPLE", window, Decimal(str(flat_threshold)) * 100
    ).build()
    projection = InputSettings(window=window).projection()
    return RecordedPredictionEnv(
        dataset.history.snapshot(),
        ArrayProjection(projection),
        AccuracyRule(tuple(DirectionBand)),
        start - 1,
        stop - 1,
    )
