"""Assemble the published wrapper; no replacement conversion or private mutation."""

from collections.abc import Hashable

from skrl.envs.wrappers.torch import wrap_env
from skrl.envs.wrappers.torch.pettingzoo_envs import PettingZooWrapper

from game_pettingzoo.environment import MatrixParallel
from game_skrl.environment import SkrlCollection
from game_skrl.preflight import validate_stock_space
from game_skrl.reset import RequestedReset


def wrap_parallel[ActionT: Hashable](
    environment: MatrixParallel[ActionT],
) -> SkrlCollection[ActionT]:
    validate_stock_space(environment.specification, environment.history_space)
    resetter = RequestedReset(environment)
    stock = wrap_env(resetter, wrapper="pettingzoo", verbose=False)
    if not isinstance(stock, PettingZooWrapper):
        raise TypeError("expected the published skrl PettingZooWrapper")
    return SkrlCollection(environment, stock, resetter)
