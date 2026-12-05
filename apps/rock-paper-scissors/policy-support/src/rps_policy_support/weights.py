"""Load only tensor state dictionaries from packaged, trusted RPS checkpoints."""

from importlib.resources import files
from typing import TypeIs

import torch
from torch import Tensor


def _state_dictionary(value: object) -> TypeIs[dict[str, Tensor]]:
    return (
        isinstance(value, dict)
        and bool(value)
        and all(
            isinstance(key, str) and isinstance(item, Tensor)
            for key, item in value.items()
        )
    )


def load_parameters(package: str, expected_format: str) -> dict[str, Tensor]:
    with files(package).joinpath("weights.pt").open("rb") as stream:
        checkpoint: object = torch.load(stream, weights_only=True, map_location="cpu")
    if not isinstance(checkpoint, dict) or checkpoint.get("format") != expected_format:
        raise ValueError("Unrecognized packaged RPS checkpoint format")
    parameters: object = checkpoint.get("parameters")
    if not _state_dictionary(parameters):
        raise ValueError("Packaged RPS checkpoint requires a tensor state dictionary")
    return parameters
