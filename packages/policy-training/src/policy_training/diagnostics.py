"""Callback attribution and explicit dense storage accompany native pyperf results."""

from dataclasses import asdict

from game_benchmarks.reporting import operation_reports
from game_benchmarks.telemetry import BenchmarkTelemetry
from game_engine.middleware.callbacks import CallbackMiddleware
from policy_support.artifacts.files import write_json
from policy_training.experiment import Experiment
from policy_training.measurement import expected_counts, retained_memory
from policy_training.settings.commands import DiagnosticCommand
from policy_training.stages import TrainingStage, TrainingStageLabeler
from policy_training.versions import current_versions


def diagnose(command: DiagnosticCommand) -> None:
    telemetry = BenchmarkTelemetry[TrainingStage](
        command.sample_limit, TrainingStageLabeler()
    )
    experiment = Experiment(command.experiment)
    results = experiment.train(
        command.segments, CallbackMiddleware(telemetry.callbacks)
    )
    rounds = sum(result.rounds for result in results)
    telemetry.require_counts(
        expected_counts(command.experiment, command.segments, rounds)
    )
    storage = []
    for snapshot in experiment.snapshots():
        shape = snapshot.table.metadata.shape
        storage.append(
            {
                "player": snapshot.table.metadata.player.name,
                "q_bytes": shape.payload_bytes,
                "visit_bytes": shape.entries * 8,
                "rng_bytes": len(snapshot.random_state),
            }
        )
    command.report.parent.mkdir(parents=True, exist_ok=True)
    write_json(
        command.report,
        {
            "format": "matrix-training-diagnostics-v1",
            "configuration": command.experiment.model_dump(mode="json"),
            "versions": asdict(current_versions()),
            "operations": [
                item.model_dump(mode="json")
                for item in operation_reports(telemetry.timings)
            ],
            "dense_storage": storage,
            "python_memory": retained_memory(command.experiment, command.segments),
            "memory_scope": "separate fresh experiment: tracemalloc Python retention/peak plus declared CPU Q/visit and RNG bytes; excludes native tensor allocator and process overhead",
        },
    )
