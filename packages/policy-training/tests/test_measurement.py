"""Counts distinguish updates/feedback and memory tracing cannot clobber a caller."""

import tracemalloc

import pytest

from game_engine.measurement.samples import Operation
from policy_training.measurement import expected_counts, retained_memory
from rock_paper_scissors.training.experiments import (
    OpponentExperiment,
    SelfPlayExperiment,
)


def test_memory_scope_and_self_play_update_counts() -> None:
    config = SelfPlayExperiment(rounds=2)
    counts = expected_counts(config, 1, 2)
    assert counts[Operation.LEARNER_UPDATE] == 4
    assert counts[Operation.FEEDBACK] == 0
    memory = retained_memory(config, 1)
    assert 0 <= memory["retained_python_bytes"] <= memory["peak_python_bytes"]
    assert not tracemalloc.is_tracing()


def test_existing_tracer_is_preserved() -> None:
    tracemalloc.start()
    try:
        with pytest.raises(RuntimeError, match="another allocation tracer"):
            retained_memory(OpponentExperiment(rounds=2), 1)
        assert tracemalloc.is_tracing()
    finally:
        tracemalloc.stop()
