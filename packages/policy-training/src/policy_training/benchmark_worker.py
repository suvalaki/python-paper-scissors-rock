"""Native pyperf workers benchmark repeatable fresh experiments."""

import sys
from typing import override

from pyperf import Runner

from game_benchmarks.telemetry import BenchmarkTelemetry
from game_engine.middleware.callbacks import CallbackMiddleware
from policy_training.benchmark_settings import BenchmarkJob
from policy_training.experiment import Experiment
from policy_training.measurement import expected_counts
from policy_training.stages import TrainingStage, TrainingStageLabeler


class PlainWorkload:
    def __init__(self, job: BenchmarkJob) -> None:
        self.job = job

    def __call__(self) -> None:
        Experiment(self.job.experiment).train(self.job.segments)


class CallbackWorkload(PlainWorkload):
    @override
    def __call__(self) -> None:
        telemetry = BenchmarkTelemetry[TrainingStage](1024, TrainingStageLabeler())
        results = Experiment(self.job.experiment).train(
            self.job.segments, CallbackMiddleware(telemetry.callbacks)
        )
        telemetry.require_counts(
            expected_counts(
                self.job.experiment,
                self.job.segments,
                sum(item.rounds for item in results),
            )
        )


def main(args: list[str] | None = None) -> None:
    arguments = sys.argv[1:] if args is None else args
    job = BenchmarkJob.model_validate_json(arguments[0])
    runner = Runner(
        program_args=("-m", "policy_training.benchmark_worker", job.model_dump_json()),
        metadata=job.metadata(),
    )
    runner.parse_args(arguments[1:])
    runner.bench_func("training_fresh_plain", PlainWorkload(job))
    runner.bench_func("training_fresh_callbacks", CallbackWorkload(job))
    runner.bench_command(
        "training_cli_startup", [sys.executable, "-m", "policy_training.startup_probe"]
    )


if __name__ == "__main__":
    main()
