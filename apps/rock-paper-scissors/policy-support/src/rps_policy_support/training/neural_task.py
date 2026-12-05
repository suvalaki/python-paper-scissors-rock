"""PettingZoo RPS benchmark against a cycling opponent with a seeded opening."""

from functools import partial

from policy_training.neural.tasks import Experiment
from rps_policy_support.training.neural_environment import RpsEnv


def make_experiment() -> Experiment:
    factory = partial(RpsEnv, horizon=64, window=8)
    return Experiment(factory, factory, factory, splits=None)
