"""Application-owned named model configurations and artifacts, independent of ticker code."""

from __future__ import annotations

import tomllib
from contextlib import contextmanager
from functools import cache
from importlib.resources import as_file, files
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field

from deep_q_policy import build_q_network
from rps_policy_support.input_settings import InputSettings

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from dataset_support.features import FeatureSchema
    from deep_q_policy.torch.network import DeepQNetwork
    from neural_policy_support.base import Inference
    from neural_policy_support.observations import FeatureWindow


class Architecture(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    kind: Literal["numeric-mlp"]
    width: int = Field(ge=4, multiple_of=4)
    discount: float = Field(ge=0, le=1)


class DqnInstance(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    id: str = Field(pattern="^[a-z][a-z0-9-]*$")
    label: str
    dataset: str = Field(min_length=1)
    inputs: InputSettings = Field(default_factory=InputSettings)
    configuration: Architecture
    legacy_input_identity: str | None = None

    def build(self, numeric_dim: int, width: int) -> DeepQNetwork:
        return build_q_network(numeric_dim, action_count=3, width=width)

    def frozen(self, schema: FeatureSchema) -> Inference[FeatureWindow, int]:
        from neural_policy_support.torch.window import WindowPolicy
        from rps_policy_support.weights import load_parameters

        projection = self.inputs.projection()
        parameters = load_parameters(
            "rps_dqn_policy",
            "marketrl-dqn-v1",
            f"weights/{self.id}.pt",
            identifier=self.id,
            input_identity=projection.compatibility_identity(schema, "prediction"),
            legacy_identity=self.legacy_input_identity,
        )
        model = self.build(len(projection.names), self.configuration.width)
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
    policies: tuple[DqnInstance, ...]


@cache
def named_policies() -> tuple[DqnInstance, ...]:
    with files(__package__).joinpath("instances.toml").open("rb") as stream:
        catalogue = Catalogue.model_validate(tomllib.load(stream))
    if len({p.id for p in catalogue.policies}) != len(catalogue.policies):
        raise ValueError("named policy IDs must be unique")
    return catalogue.policies


def named_policy(identifier: str = "market-dqn") -> DqnInstance:
    for policy in named_policies():
        if policy.id == identifier:
            return policy
    raise ValueError(f"unknown model instance {identifier!r}")
