"""Fault quarantine, preflight and safe-boundary data restore regressions."""

from dataclasses import replace

import pytest
import torch
from learner_tests.support import backend, session

from game_engine.domain.boundaries import RoundLimitReached
from game_engine.domain.identities import DecisionId
from game_engine.domain.rewards import Reward
from policy_support.tabular.data import TableData
from policy_support.tabular.identities import StateId
from policy_support.tabular.models import LearningSample
from skrl_policy_support.lifecycle import BackendStatus


def test_exception_after_library_mutation_needs_explicit_restore(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    learner = backend()
    safe = learner.snapshot()
    learner.begin(session())
    prepared = learner.prepare(DecisionId(session(), 1), StateId(0))
    original = learner.agent.post_interaction

    def fail(*, timestep: int, timesteps: int) -> None:
        original(timestep=timestep, timesteps=timesteps)
        raise RuntimeError("failure after library mutation")

    with monkeypatch.context() as patch:
        patch.setattr(learner.agent, "post_interaction", fail)
        with pytest.raises(RuntimeError, match="after library"):
            learner.learn(
                LearningSample(
                    prepared.decision,
                    prepared.state,
                    prepared.action,
                    Reward(1),
                    StateId(1),
                    RoundLimitReached(),
                )
            )
    learner.finish()
    assert learner.status is BackendStatus.FAULTED
    with pytest.raises(RuntimeError):
        learner.snapshot()
    with pytest.raises(RuntimeError):
        learner.begin(session(2))
    learner.restore(safe)
    assert learner.snapshot() == safe
    learner.begin(session(2))
    learner.finish()


def test_numeric_input_rejection_is_atomic_and_library_overflow_is_faulted() -> None:
    learner = backend()
    safe = learner.snapshot()
    maximum = float(torch.finfo(torch.float32).max)
    rows = list(safe.table.values)
    rows[1] = (maximum,) * 3
    learner.restore(
        replace(
            safe, table=TableData(safe.table.metadata, tuple(rows), safe.table.visits)
        )
    )
    learner.begin(session())
    prepared = learner.prepare(DecisionId(session(), 1), StateId(0))
    sample = LearningSample(
        prepared.decision,
        prepared.state,
        prepared.action,
        Reward(1e40),
        StateId(1),
        RoundLimitReached(),
    )
    with pytest.raises(ValueError, match="float32"):
        learner.learn(sample)
    assert learner.status is BackendStatus.ACTIVE and learner.updates == 0
    with pytest.raises(ValueError, match="nonfinite"):
        learner.learn(replace(sample, reward=Reward(maximum)))
    assert learner.status is BackendStatus.FAULTED
    learner.restore(safe)


@pytest.mark.parametrize(
    "observation",
    [
        None,
        torch.tensor([[0.0]]),
        torch.tensor([0]),
        torch.tensor([[-1]]),
        torch.tensor([[11]]),
        torch.tensor([[True]]),
    ],
)
def test_model_checks_public_library_input_shape_and_type(observation: object) -> None:
    learner = backend()
    before = learner.model.generator.get_state().clone()
    with pytest.raises(ValueError):
        learner.model.compute({"observations": observation})
    assert torch.equal(before, learner.model.generator.get_state())


def test_seed_bounds_and_table_snapshot_validation() -> None:
    for seed in (-1, True, 2**64):
        with pytest.raises(ValueError):
            backend(seed=seed)
    learner = backend()
    snapshot = learner.snapshot()
    with pytest.raises(ValueError):
        replace(snapshot, updates=True)
    with pytest.raises(ValueError):
        replace(snapshot, updates=1)
    with pytest.raises(ValueError):
        replace(snapshot, random_state=b"")
    with pytest.raises(ValueError):
        replace(snapshot.table, values=())
    with pytest.raises(ValueError):
        replace(snapshot.table, visits=((0,),) * len(snapshot.table.visits))
    rows = list(snapshot.table.values)
    rows[-1] = (1.0, 0.0, 0.0)
    with pytest.raises(ValueError, match="terminal"):
        replace(snapshot.table, values=tuple(rows))


def test_cpu_allocation_does_not_inherit_ambient_device_and_owners_can_quarantine() -> (
    None
):
    with torch.device("meta"):
        learner = backend()
        snapshot = learner.snapshot()
        learner.begin(session())
        prepared = learner.prepare(DecisionId(session(), 1), StateId(0))
        learner.learn(
            LearningSample(
                prepared.decision,
                prepared.state,
                prepared.action,
                Reward(1),
                StateId(1),
                RoundLimitReached(),
            )
        )
        learner.restore(snapshot)
        assert learner.model.values.device.type == "cpu"
        learner.begin(session(2))
        learner.quarantine()
        learner.finish()
        assert learner.status is BackendStatus.FAULTED
        with pytest.raises(RuntimeError):
            learner.begin(session(3))
        learner.restore(snapshot)
