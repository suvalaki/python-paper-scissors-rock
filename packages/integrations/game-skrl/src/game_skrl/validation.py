"""Validate stock tensors into nominal IDs and finite scalars without Any escape."""

from collections.abc import Mapping
from math import isfinite
from typing import TypeIs

import torch
from torch import Tensor

from game_engine.domain.players import PlayerPair
from game_pettingzoo.players import AGENTS


def tensor(
    value: object, *, dtypes: tuple[torch.dtype, ...], shape: tuple[int, ...]
) -> Tensor:
    if not isinstance(value, Tensor):
        raise TypeError("framework result must be a Tensor")
    if (
        value.dtype not in dtypes
        or tuple(value.shape) != shape
        or value.device.type != "cpu"
        or value.layout != torch.strided
    ):
        raise ValueError("unexpected tensor dtype, shape, device or layout")
    return value


def index(value: object, *, count: int, dtypes: tuple[torch.dtype, ...]) -> int:
    scalar: object = tensor(value, dtypes=dtypes, shape=(1, 1)).item()
    if type(scalar) is not int or not 0 <= scalar < count:
        raise ValueError("tensor index is outside the declared domain")
    return scalar


def reward(value: object) -> float:
    scalar: object = tensor(value, dtypes=(torch.float32,), shape=(1, 1)).item()
    if not isinstance(scalar, float) or not isfinite(scalar):
        raise ValueError("reward must be finite float32")
    return scalar


def flag(value: object) -> bool:
    scalar: object = tensor(value, dtypes=(torch.bool,), shape=(1, 1)).item()
    if not isinstance(scalar, bool):
        raise ValueError("boundary flag must be boolean")
    return scalar


def is_mapping(value: object) -> TypeIs[Mapping[object, object]]:
    return isinstance(value, Mapping)


def players(value: object) -> PlayerPair[object]:
    if not is_mapping(value):
        raise TypeError("framework result must be a player mapping")
    mapping: Mapping[object, object] = value
    if set(mapping) != set(AGENTS):
        raise ValueError("framework result must contain exactly both players")
    return PlayerPair(mapping["first"], mapping["second"])


def infos(value: object) -> None:
    pair = players(value)
    if not isinstance(pair.first, Mapping) or not isinstance(pair.second, Mapping):
        raise TypeError("player info must be a mapping")
