"""Application-owned named model configurations and artifacts, independent of ticker code."""

from __future__ import annotations

import tomllib
from contextlib import contextmanager
from functools import cache
from importlib.resources import as_file, files
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field

from actor_critic_policy import ModelKind, build_model
from rps_policy_support.input_settings import InputSettings

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from actor_critic_policy.torch.network import ActorCritic
    from dataset_support.features import FeatureSchema
    from neural_policy_support.base import Inference
    from neural_policy_support.observations import FeatureWindow


class Architecture(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    kind: ModelKind
    width: int = Field(ge=4, multiple_of=4)


class PpoInstance(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    id: str = Field(pattern="^[a-z][a-z0-9-]*$")
    label: str
    dataset: str = Field(min_length=1)
    inputs: InputSettings = Field(default_factory=InputSettings)
    configuration: Architecture
    legacy_input_identity: str | None = None

    def build(self, numeric_dim: int, vocab_size: int, width: int) -> ActorCritic:
        return build_model(
            self.configuration.kind,
            numeric_dim,
            vocab_size,
            3,
            width,
            self.inputs.projection().calendar_index,
        )

    def frozen(self, schema: FeatureSchema) -> Inference[FeatureWindow, int]:
        from neural_policy_support.torch.window import WindowPolicy
        from rps_policy_support.weights import load_parameters

        projection = self.inputs.projection()
        parameters = load_parameters(
            "rps_ppo_policy",
            "marketrl-actor-critic-v1",
            f"weights/{self.id}.pt",
            identifier=self.id,
            input_identity=projection.compatibility_identity(schema, "prediction"),
            legacy_identity=self.legacy_input_identity,
        )
        model = self.build(
            len(projection.names),
            projection.tokenizer.vocabulary_size,
            self.configuration.width,
        )
        model.load_state_dict(parameters, strict=True)
        return WindowPolicy(model)

    @contextmanager
    def checkpoint(self) -> Generator[Path]:
        path = files(__package__).joinpath("weights", f"{self.id}.pt")
        with as_file(path) as resolved:
            yield resolved


class Catalogue(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    schema_version: Literal[1]
    policies: tuple[PpoInstance, ...]


@cache
def named_policies() -> tuple[PpoInstance, ...]:
    with files(__package__).joinpath("instances.toml").open("rb") as stream:
        catalogue = Catalogue.model_validate(tomllib.load(stream))
    if len({p.id for p in catalogue.policies}) != len(catalogue.policies):
        raise ValueError("named policy IDs must be unique")
    return catalogue.policies


def named_policy(identifier: str) -> PpoInstance:
    for policy in named_policies():
        if policy.id == identifier:
            return policy
    raise ValueError(f"unknown model instance {identifier!r}")
