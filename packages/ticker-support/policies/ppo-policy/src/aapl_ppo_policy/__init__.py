"""Packaged AAPL PPO instances, their architecture settings and frozen weights."""

from __future__ import annotations

import tomllib
from contextlib import contextmanager
from enum import StrEnum
from functools import cache
from importlib.resources import as_file, files
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field

from actor_critic_policy import ModelKind, build_model

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from torch_ppo_backend.network import ActorCritic


class PolicyId(StrEnum):
    MLP = "market-mlp"
    TRANSFORMER = "market-transformer"
    NEWS = "market-news"
    TWO_TOWER = "market-two-tower"


class Architecture(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    kind: ModelKind
    width: int = Field(ge=4, multiple_of=4)


class MarketPpoPolicy(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    id: PolicyId
    label: str
    configuration: Architecture

    def build(self, numeric_dim: int, vocab_size: int, width: int) -> ActorCritic:
        """Create the trainable actor and critic for three actions and a day-gap feature."""
        return build_model(
            self.configuration.kind, numeric_dim, vocab_size, 3, width, 5
        )

    @contextmanager
    def checkpoint(self) -> Generator[Path]:
        path = files(__package__).joinpath("weights", f"{self.id.value}.pt")
        with as_file(path) as resolved:
            yield resolved


class Catalogue(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    schema_version: Literal[1]
    policies: tuple[MarketPpoPolicy, ...]


@cache
def named_policies() -> tuple[MarketPpoPolicy, ...]:
    with files(__package__).joinpath("policies.toml").open("rb") as stream:
        return Catalogue.model_validate(tomllib.load(stream)).policies


def named_policy(identifier: PolicyId) -> MarketPpoPolicy:
    return next(policy for policy in named_policies() if policy.id == identifier)
