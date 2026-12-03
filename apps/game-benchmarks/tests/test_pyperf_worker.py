"""Native pyperf workers exchange validated jobs and write standard result JSON."""

import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError
from pyperf import BenchmarkSuite

from game_benchmarks.job import BenchmarkJob
from game_benchmarks.settings import WorkloadSettings


def small_job() -> BenchmarkJob:
    return BenchmarkJob(
        workload=WorkloadSettings(
            rounds=2, choices=2, seed=7, sample_limit=1, history_window=1
        ),
        git_revision="test-revision",
        source_sha256="test-source",
    )


def test_job_round_trip_preserves_validated_workload_and_source_identity() -> None:
    job = small_job()
    restored = BenchmarkJob.model_validate_json(job.model_dump_json())
    assert restored == job
    assert isinstance(restored.workload, WorkloadSettings)
    assert restored.metadata() == {
        "configured_rounds": 2,
        "headless_choices": 2,
        "seed": 7,
        "sample_limit": 1,
        "history_window": 1,
        "git_revision": "test-revision",
        "source_sha256": "test-source",
    }


def test_job_rejects_unknown_transport_fields() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        BenchmarkJob.model_validate_json(
            '{"workload":{},"git_revision":"revision","source_sha256":"source",'
            '"unknown":true}'
        )


def test_real_pyperf_workers_write_a_loadable_native_suite(tmp_path: Path) -> None:
    output = tmp_path / "native.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "game_benchmarks.worker",
            small_job().model_dump_json(),
            "--processes",
            "1",
            "--values",
            "1",
            "--loops",
            "1",
            "--warmups",
            "0",
            "--min-time",
            "0.001",
            "--output",
            str(output),
        ],
        capture_output=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    suite = BenchmarkSuite.load(str(output))
    assert suite.get_benchmark_names() == [
        "headless_plain",
        "headless_callbacks",
        "console_callbacks",
        "startup",
    ]
    for name in suite.get_benchmark_names():
        benchmark = suite.get_benchmark(name)
        assert benchmark.get_values()
        assert all(value > 0 for value in benchmark.get_values())
        metadata = benchmark.get_metadata()
        assert metadata["configured_rounds"] == 2
        assert metadata["headless_choices"] == 2
        assert metadata["seed"] == 7
        assert metadata["git_revision"] == "test-revision"
        assert metadata["source_sha256"] == "test-source"


def test_worker_rejects_invalid_workload_before_creating_results(
    tmp_path: Path,
) -> None:
    output = tmp_path / "invalid.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "game_benchmarks.worker",
            '{"workload":{"rounds":0},"git_revision":"revision",'
            '"source_sha256":"source"}',
            "--output",
            str(output),
        ],
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert result.returncode != 0
    assert b"workload.rounds" in result.stderr
    assert not output.exists()
