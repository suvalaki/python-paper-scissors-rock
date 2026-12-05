"""Bind the installed AAPL DQN instance to the price forecasting task."""

from functools import partial

from aapl_dqn_policy import named_policy
from aapl_market_news.settings import TICKER, AaplMarketNewsSettings
from policy_training.neural.environments.base import FEATURES
from policy_training.neural.tasks import DqnTask
from ticker_support.training_task import WINDOW, numeric_experiment


def build_task(identifier: str) -> DqnTask:
    instance = named_policy()
    if instance.id != identifier:
        raise ValueError(f"unknown AAPL DQN instance: {identifier}")
    architecture = instance.configuration
    return DqnTask(
        identifier=identifier,
        experiment=lambda: numeric_experiment(
            AaplMarketNewsSettings().builder().build().history.snapshot(), TICKER
        ),
        numeric_dim=FEATURES,
        action_count=3,
        width=architecture.width,
        discount=architecture.discount,
        build=partial(instance.build, FEATURES),
        checkpoint=instance.checkpoint,
        window=WINDOW,
    )
