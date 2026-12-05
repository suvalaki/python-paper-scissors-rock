"""Portable schema v1 for inference; checkpoint state lives separately."""

from collections.abc import Hashable
from dataclasses import asdict
from pathlib import Path

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification
from policy_support.artifacts.base import ActionCodec
from policy_support.artifacts.files import read_json, write_json
from policy_support.artifacts.json_data import integer, mapping, number, sequence, text
from policy_support.artifacts.metadata import (
    METADATA_FIELDS,
    decode_metadata,
    encode_metadata,
)
from policy_support.artifacts.models import InferenceArtifact, LearnerVersions
from policy_support.tabular.data import TableData
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.options import DEFAULT_LIMITS
from policy_support.tabular.parameters import Algorithm, LearningParameters

TABLE_FIELDS = {
    "format",
    "metadata",
    "algorithm",
    "parameters",
    "versions",
    "values",
    "visits",
}


def load_catalogue_table[ActionT: Hashable](
    path: Path,
    catalogue: ChoiceCatalogue[ActionT],
    codec: ActionCodec[ActionT],
    limits: TableLimits = DEFAULT_LIMITS,
) -> InferenceArtifact[ActionT]:
    """Read the declared game; the frozen policy verifies the actual game at start."""
    raw = read_json(path)
    data = mapping(raw, TABLE_FIELDS)
    metadata = mapping(data["metadata"], METADATA_FIELDS)
    count = len(catalogue.actions)
    rewards = tuple(
        tuple(number(cell) for cell in sequence(row, count))
        for row in sequence(metadata["rewards"], count)
    )
    specification = MatrixSpecification(
        catalogue, rewards, number(metadata["tolerance"])
    )
    player = PlayerId.__members__.get(text(metadata["player"]))
    if player is None:
        raise ValueError("unsupported player identity")
    return decode_table(raw, specification, player, codec, limits)


def encode_table[ActionT: Hashable](
    artifact: InferenceArtifact[ActionT], codec: ActionCodec[ActionT]
) -> dict[str, object]:
    return {
        "format": "matrix-inference-v1",
        "metadata": encode_metadata(artifact.table.metadata, codec),
        "algorithm": artifact.algorithm.value,
        "parameters": asdict(artifact.parameters),
        "versions": asdict(artifact.versions),
        "values": artifact.table.values,
        "visits": artifact.table.visits,
    }


def decode_table[ActionT: Hashable](
    value: object,
    specification: MatrixSpecification[ActionT],
    player: PlayerId,
    codec: ActionCodec[ActionT],
    limits: TableLimits = DEFAULT_LIMITS,
) -> InferenceArtifact[ActionT]:
    data = mapping(
        value,
        {
            "format",
            "metadata",
            "algorithm",
            "parameters",
            "versions",
            "values",
            "visits",
        },
    )
    if data["format"] != "matrix-inference-v1":
        raise ValueError("unsupported inference format")
    metadata = decode_metadata(data["metadata"], specification, player, codec, limits)
    shape = metadata.shape
    values = tuple(
        tuple(number(cell) for cell in sequence(row, shape.choice_count))
        for row in sequence(data["values"], shape.state_count)
    )
    visits = tuple(
        tuple(integer(cell) for cell in sequence(row, shape.choice_count))
        for row in sequence(data["visits"], shape.state_count)
    )
    parameters = mapping(data["parameters"], {"learning_rate", "epsilon"})
    versions = mapping(data["versions"], {"skrl", "torch", "backend", "support"})
    return InferenceArtifact(
        TableData(metadata, values, visits),
        Algorithm(text(data["algorithm"])),
        LearningParameters(
            number(parameters["learning_rate"]), number(parameters["epsilon"])
        ),
        LearnerVersions(
            *(text(versions[key]) for key in ("skrl", "torch", "backend", "support"))
        ),
    )


def load_table[ActionT: Hashable](
    path: Path,
    specification: MatrixSpecification[ActionT],
    player: PlayerId,
    codec: ActionCodec[ActionT],
    limits: TableLimits = DEFAULT_LIMITS,
) -> InferenceArtifact[ActionT]:
    return decode_table(read_json(path), specification, player, codec, limits)


def save_table[ActionT: Hashable](
    path: Path, artifact: InferenceArtifact[ActionT], codec: ActionCodec[ActionT]
) -> None:
    write_json(path, encode_table(artifact, codec))
