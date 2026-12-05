"""Real native pyperf files and producer-shaped diagnostics require no benchmark run."""

import json
from pathlib import Path

import pyperf
import pytest

from game_benchmarks.diagnostics import DiagnosticReport
from game_benchmarks.schemas import MemoryPoint, OperationReport
from game_benchmarks.settings import WorkloadSettings
from game_engine.measurement.samples import Operation


@pytest.fixture
def native_report(tmp_path: Path) -> Path:
    run = pyperf.Run(
        (0.1, 0.2, 0.3),
        metadata={
            "name": "matrix",
            "unit": "second",
            "loops": 1,
            "source_sha256": "f" * 64,
        },
        collect_metadata=False,
    )
    suite = pyperf.BenchmarkSuite((pyperf.Benchmark((run,)),))
    path = tmp_path / "matrix.pyperf.json"
    suite.dump(str(path))
    return path


@pytest.fixture
def diagnostic_report(tmp_path: Path) -> Path:
    operation = OperationReport(
        operation=Operation.POLICY_DECISION,
        count=4,
        retained_samples=4,
        total_wall_ns=100,
        total_cpu_ns=80,
        median_recent_ns=25,
        p99_recent_ns=30,
        min_ns=20,
        max_ns=30,
    )
    snapshot = DiagnosticReport(
        workload=WorkloadSettings(
            rounds=4, choices=3, seed=17, sample_limit=5, history_window=2
        ),
        git_revision="revision",
        source_sha256="f" * 64,
        operations=[operation],
        application_operations=[],
        history_memory=[
            MemoryPoint(rounds=4, retained_python_bytes=1024, peak_python_bytes=2048)
        ],
    )
    path = tmp_path / "diagnostics.json"
    path.write_text(snapshot.model_dump_json(), encoding="utf-8")
    return path


@pytest.fixture
def training_diagnostic_report(tmp_path: Path) -> Path:
    operation = OperationReport(
        operation=Operation.LEARNER_UPDATE,
        count=4,
        retained_samples=4,
        total_wall_ns=120,
        total_cpu_ns=90,
        median_recent_ns=30,
        p99_recent_ns=35,
        min_ns=25,
        max_ns=35,
    )
    payload = {
        "format": "matrix-training-diagnostics-v1",
        "configuration": {
            "kind": "opponents",
            "learner": {"kind": "sarsa", "history": 1},
            "rounds": 4,
            "actions": ["rock", "paper", "scissors"],
        },
        "versions": {"skrl": "1", "torch": "2", "backend": "3", "support": "4"},
        "operations": [operation.model_dump(mode="json")],
        "dense_storage": [
            {"player": "SECOND", "q_bytes": 132, "visit_bytes": 264, "rng_bytes": 5056}
        ],
        "python_memory": {"retained_python_bytes": 1024, "peak_python_bytes": 2048},
        "memory_scope": "Separate fresh experiment; Python and declared dense payload only",
    }
    path = tmp_path / "training-diagnostics.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path
