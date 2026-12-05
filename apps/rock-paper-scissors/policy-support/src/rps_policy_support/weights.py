"""Load only tensor state dictionaries from packaged, trusted RPS checkpoints."""

from importlib.resources import files
from typing import TypeIs

import torch
from torch import Tensor

from neural_policy_support.compatibility import require_input_identity


def _state_dictionary(value: object) -> TypeIs[dict[str, Tensor]]:
    return (
        isinstance(value, dict)
        and bool(value)
        and all(
            isinstance(key, str) and isinstance(item, Tensor)
            for key, item in value.items()
        )
    )


def load_parameters(
    package: str,
    expected_format: str,
    filename: str = "weights.pt",
    *,
    identifier: str | None = None,
    input_identity: str | None = None,
    legacy_identity: str | None = None,
) -> dict[str, Tensor]:
    with files(package).joinpath(filename).open("rb") as stream:
        checkpoint: object = torch.load(stream, weights_only=True, map_location="cpu")
    if not isinstance(checkpoint, dict) or checkpoint.get("format") != expected_format:
        raise ValueError("Unrecognized packaged RPS checkpoint format")
    parameters: object = checkpoint.get("parameters")
    if not _state_dictionary(parameters):
        raise ValueError("Packaged RPS checkpoint requires a tensor state dictionary")
    metadata: object = checkpoint.get("metadata", checkpoint.get("spec", {}))
    _require_metadata(metadata, identifier, input_identity, legacy_identity)
    if any(not bool(torch.isfinite(tensor).all()) for tensor in parameters.values()):
        raise ValueError("checkpoint parameters must be finite")
    return parameters


def _require_metadata(
    metadata: object,
    identifier: str | None,
    input_identity: str | None,
    legacy_identity: str | None,
) -> None:
    if not isinstance(metadata, dict):
        raise ValueError("checkpoint metadata must be an object")
    if identifier is not None and metadata.get("run") != identifier:
        raise ValueError("checkpoint belongs to a different named model")
    recorded: object = metadata.get("input_identity")
    if recorded is not None and not isinstance(recorded, str):
        raise ValueError("checkpoint input identity must be a string")
    require_input_identity(input_identity, recorded, legacy_identity)
