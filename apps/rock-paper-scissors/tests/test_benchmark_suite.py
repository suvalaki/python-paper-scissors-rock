"""The concrete worker preserves generic and application workloads together."""

import subprocess
import sys
from pathlib import Path

from pyperf import BenchmarkSuite

from game_benchmarks.job import BenchmarkJob
from game_benchmarks.settings import WorkloadSettings


def test_native_app_suite_runs_all_four_registered_workloads(tmp_path: Path) -> None:
    output = tmp_path / "app.json"
    job = BenchmarkJob(
        workload=WorkloadSettings(rounds=2, choices=2),
        git_revision="test",
        source_sha256="test",
    )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "rock_paper_scissors.benchmarks.worker",
            job.model_dump_json(),
            "--processes",
            "1",
            "--values",
            "1",
            "--loops",
            "1",
            "--warmups",
            "0",
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    suite = BenchmarkSuite.load(str(output))
    assert suite.get_benchmark_names() == [
        "headless_plain",
        "headless_callbacks",
        "console_callbacks",
        "startup",
    ]
    assert all(
        suite.get_benchmark(name).get_metadata()["application"] == "rock-paper-scissors"
        for name in suite.get_benchmark_names()
    )
