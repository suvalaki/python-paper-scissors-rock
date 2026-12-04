"""Application assembly owns training files and reporting, not update formulas."""

import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from policy_support.artifacts.files import write_json
from policy_support.artifacts.models import InferenceArtifact
from policy_support.artifacts.tables import encode_table, load_table
from policy_support.artifacts.text import TextActions
from policy_training.checkpoints import export_primary, load_checkpoint, save_checkpoint
from policy_training.collection import SegmentResult
from policy_training.evaluation import EvaluationParticipant, evaluate
from policy_training.experiment import Experiment
from policy_training.settings.commands import (
    EvaluationCommand,
    ResumeCommand,
    TrainCommand,
    TrainingOutputs,
)
from policy_training.versions import current_versions


def _parents(paths: tuple[Path, ...]) -> None:
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)


def train(command: TrainCommand) -> None:
    _write_training(command, Experiment(command.experiment))


def resume(command: ResumeCommand) -> None:
    if command.source.resolve() in {command.table.resolve(), command.report.resolve()}:
        raise ValueError("resume inputs must not be replaced by a table/report")
    experiment = load_checkpoint(command.source)
    command.require_experiment(experiment.settings)
    _write_training(command, experiment)


def _write_training(command: TrainingOutputs, experiment: Experiment) -> None:
    results = experiment.train(command.segments)
    _parents((command.table, command.checkpoint, command.report))
    # Independent atomic files: checkpoint is the authoritative resumable output.
    save_checkpoint(command.checkpoint, experiment)
    export_primary(command.table, experiment)
    write_json(command.report, training_report(experiment, results))


def training_report(
    experiment: Experiment, results: tuple[SegmentResult, ...]
) -> dict[str, object]:
    return {
        "format": "matrix-training-report-v1",
        "category": experiment.settings.kind,
        "configuration": experiment.settings.model_dump(mode="json"),
        "versions": asdict(current_versions()),
        "next_segment": experiment.next_segment,
        "segments": [
            {
                "rounds": item.rounds,
                "first_reward": item.rewards.first,
                "second_reward": item.rewards.second,
            }
            for item in results
        ],
        "learners": [
            {
                "player": item.table.metadata.player.name,
                "updates": item.updates,
                "visited_state_actions": sum(
                    cell > 0 for row in item.table.visits for cell in row
                ),
                "available_state_actions": item.table.metadata.shape.context_states
                * item.table.metadata.shape.choice_count,
            }
            for item in experiment.snapshots()
        ],
    }


def evaluate_file(command: EvaluationCommand, behavior: EvaluationParticipant) -> None:
    artifact = load_table(
        command.table,
        command.experiment.specification(),
        command.experiment.player,
        TextActions[str](),
        command.experiment.learner.options().limits,
    )
    results = evaluate(command.experiment, artifact, command.seeds, behavior)
    source_identity = source_artifact_identity(artifact)
    _parents((command.report,))
    write_json(
        command.report,
        {
            "format": "matrix-evaluation-report-v1",
            "behavior": behavior.identity,
            "configuration": command.experiment.model_dump(mode="json"),
            "versions": asdict(current_versions()),
            "results": [asdict(item) for item in results],
            "source_artifact": source_identity,
        },
    )


def source_artifact_identity(artifact: InferenceArtifact[str]) -> dict[str, object]:
    source = encode_table(artifact, TextActions[str]())
    return {
        "algorithm": artifact.algorithm.value,
        "parameters": asdict(artifact.parameters),
        "producer_versions": asdict(artifact.versions),
        "validated_table_sha256": sha256(
            json.dumps(
                source, allow_nan=False, sort_keys=True, separators=(",", ":")
            ).encode()
        ).hexdigest(),
    }
