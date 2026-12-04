"""Shared expected callback counts and a separate Python retention probe."""

import gc
import tracemalloc

from game_engine.measurement.samples import Operation
from policy_training.experiment import Experiment
from policy_training.settings.experiments import ExperimentSettings, SelfPlayExperiment


def expected_counts(
    settings: ExperimentSettings, segments: int, rounds: int
) -> dict[Operation, int]:
    learners = 2 if isinstance(settings, SelfPlayExperiment) else 1
    return {
        Operation.SESSION: segments,
        Operation.RESET: segments,
        Operation.CLEANUP: segments,
        Operation.POLICY_DECISION: 2 * rounds,
        Operation.ACTION_ENCODING: rounds,
        Operation.COLLECTION: rounds,
        Operation.LEARNER_UPDATE: learners * rounds,
        Operation.FEEDBACK: (2 - learners) * rounds,
    }


def retained_memory(settings: ExperimentSettings, segments: int) -> dict[str, int]:
    if tracemalloc.is_tracing():
        raise RuntimeError(
            "run training memory diagnostics without another allocation tracer"
        )
    gc.collect()
    tracemalloc.start()
    try:
        experiment = Experiment(settings)
        experiment.train(segments)
        gc.collect()
        retained, peak = tracemalloc.get_traced_memory()
        # Keep the owned learner alive until after the measurement.
        experiment.require_boundary()
        return {"retained_python_bytes": retained, "peak_python_bytes": peak}
    finally:
        tracemalloc.stop()
