"""Dataset evaluation writes source/partition-qualified reports through shared files."""

from dataclasses import asdict

from policy_support.artifacts.files import write_json
from policy_support.artifacts.tables import load_table
from policy_support.artifacts.text import TextActions
from policy_training.application import source_artifact_identity
from policy_training.evaluation import EvaluationParticipant
from policy_training.series.evaluation import evaluate_dataset
from policy_training.settings.commands import DatasetEvaluationCommand
from policy_training.versions import current_versions


def evaluate_dataset_file(
    command: DatasetEvaluationCommand, behavior: EvaluationParticipant
) -> None:
    settings = command.experiment
    artifact = load_table(
        command.table,
        settings.specification(),
        settings.player,
        TextActions[str](),
        settings.learner.options().limits,
    )
    results = evaluate_dataset(
        settings, artifact, command.partition, command.seeds, behavior
    )
    command.report.parent.mkdir(parents=True, exist_ok=True)
    write_json(
        command.report,
        {
            "format": "matrix-dataset-evaluation-report-v1",
            "behavior": behavior.identity,
            "configuration": settings.model_dump(mode="json"),
            "versions": asdict(current_versions()),
            "partition": command.partition.value,
            "results": [
                asdict(item) | {"partition": item.partition.value} for item in results
            ],
            "source_artifact": source_artifact_identity(artifact),
        },
    )
