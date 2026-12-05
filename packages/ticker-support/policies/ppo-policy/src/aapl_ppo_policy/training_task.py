"""Bind each installed AAPL actor-critic instance to its forecasting task."""

from functools import partial

from aapl_market_news.settings import TICKER, AaplMarketNewsSettings
from aapl_ppo_policy import PolicyId, named_policy
from actor_critic_policy import ModelKind
from policy_training.neural.checkpoint import ModelSpec
from policy_training.neural.environments.base import FEATURES, VOCAB_SIZE
from policy_training.neural.tasks import PpoTask
from ticker_support.training_task import (
    WINDOW,
    news_experiment,
    numeric_experiment,
)


def build_task(identifier: str) -> PpoTask:
    instance = named_policy(PolicyId(identifier))
    architecture = instance.configuration
    experiment = (
        news_experiment
        if architecture.kind in (ModelKind.NEWS_FUSION, ModelKind.TWO_TOWER)
        else numeric_experiment
    )
    return PpoTask(
        identifier=identifier,
        experiment=lambda: experiment(
            AaplMarketNewsSettings().builder().build().history.snapshot(), TICKER
        ),
        model=ModelSpec(
            architecture.kind,
            FEATURES,
            VOCAB_SIZE,
            width=architecture.width,
            calendar_feature=5,
        ),
        build=partial(instance.build, FEATURES, VOCAB_SIZE),
        checkpoint=instance.checkpoint,
        window=WINDOW,
    )
