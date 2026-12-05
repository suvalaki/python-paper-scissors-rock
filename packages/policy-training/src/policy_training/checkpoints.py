"""Versioned safe-boundary checkpoints include all persistent learner RNG state."""

from base64 import b64decode, b64encode
from importlib.metadata import version
from pathlib import Path

from pydantic import TypeAdapter

from game_engine.domain.identities import PlayerId
from policy_support.artifacts.files import read_json, write_json
from policy_support.artifacts.json_data import integer, mapping, sequence, text
from policy_support.artifacts.tables import decode_table, encode_table, save_table
from policy_support.artifacts.text import TextActions
from policy_training.experiment import Experiment
from policy_training.settings.experiments import ExperimentSettings, SelfPlayExperiment
from policy_training.versions import current_versions, inference
from skrl_policy_support.snapshots import BackendSnapshot

_CONFIG = TypeAdapter[ExperimentSettings](ExperimentSettings)
_TEXT = TextActions[str]()


def save_checkpoint(path: Path, experiment: Experiment) -> None:
    snapshots = experiment.snapshots()
    write_json(
        path,
        {
            "format": "matrix-training-checkpoint-v1",
            "trainer_version": version("policy-training"),
            "configuration": experiment.settings.model_dump(mode="json"),
            "next_segment": experiment.next_segment,
            "learners": [
                {
                    "inference": encode_table(inference(snapshot), _TEXT),
                    "updates": snapshot.updates,
                    "rng": b64encode(snapshot.random_state).decode("ascii"),
                }
                for snapshot in snapshots
            ],
        },
    )


def load_checkpoint(path: Path) -> Experiment:
    data = mapping(
        read_json(path),
        {"format", "trainer_version", "configuration", "next_segment", "learners"},
    )
    if data["format"] != "matrix-training-checkpoint-v1" or data[
        "trainer_version"
    ] != version("policy-training"):
        raise ValueError("unsupported checkpoint/trainer version")
    settings = _CONFIG.validate_python(data["configuration"])
    next_segment = integer(data["next_segment"])
    positions = (
        (PlayerId.FIRST, PlayerId.SECOND)
        if isinstance(settings, SelfPlayExperiment)
        else (settings.player,)
    )
    raw = sequence(data["learners"], len(positions))
    snapshots = tuple(
        _backend(value, settings, player)
        for value, player in zip(raw, positions, strict=True)
    )
    return Experiment.restored(settings, snapshots, next_segment)


def _backend(
    value: object, settings: ExperimentSettings, player: PlayerId
) -> BackendSnapshot[str]:
    data = mapping(value, {"inference", "updates", "rng"})
    artifact = decode_table(
        data["inference"],
        settings.specification(),
        player,
        _TEXT,
        settings.learner.options().limits,
    )
    if artifact.versions != current_versions():
        raise ValueError("exact resume requires matching producer versions")
    encoded = text(data["rng"])
    if len(encoded) > 24_000:
        raise ValueError("RNG state exceeds the checkpoint limit")
    state = b64decode(encoded, validate=True)
    return BackendSnapshot(
        artifact.table,
        artifact.algorithm,
        artifact.parameters,
        integer(data["updates"]),
        state,
    )


def export_primary(path: Path, experiment: Experiment) -> None:
    snapshot = next(
        item
        for item in experiment.snapshots()
        if item.table.metadata.player is experiment.settings.player
    )
    save_table(path, inference(snapshot), _TEXT)
