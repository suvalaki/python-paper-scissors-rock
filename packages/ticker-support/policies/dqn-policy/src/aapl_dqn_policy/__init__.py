"""AAPL action-value policy and its packaged frozen checkpoint."""

from __future__ import annotations

import tomllib
from contextlib import contextmanager
from functools import cache
from importlib.resources import as_file, files
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field

from deep_q_policy import build_q_network

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from torch_dqn_backend.network import DeepQNetwork


class Architecture(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    kind: Literal["numeric-mlp"]
    width: int = Field(ge=1)
    discount: float = Field(ge=0, le=1)


class MarketDqnPolicy(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    id: Literal["market-dqn"]
    label: str
    configuration: Architecture

    def build(self, numeric_dim: int, width: int) -> DeepQNetwork:
        return build_q_network(numeric_dim, action_count=3, width=width)

    @contextmanager
    def checkpoint(self) -> Generator[Path]:
        path = files(__package__).joinpath("weights", f"{self.id}.pt")
        with as_file(path) as resolved:
            yield resolved


class Catalogue(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    schema_version: Literal[1]
    policies: tuple[MarketDqnPolicy]


@cache
def named_policy() -> MarketDqnPolicy:
    with files(__package__).joinpath("policies.toml").open("rb") as stream:
        return Catalogue.model_validate(tomllib.load(stream)).policies[0]
