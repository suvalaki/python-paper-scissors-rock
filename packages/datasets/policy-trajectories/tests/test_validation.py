"""Corrupt records cannot become complete certified joint histories."""

from dataclasses import replace
from typing import TYPE_CHECKING
from uuid import uuid4

import pytest
from dataset_tests.trajectory_support import GAME, ProbeFactory

from dataset_support.materialized import MaterializedRound
from game_engine.domain.boundaries import RoundLimitReached
from game_engine.domain.identities import DecisionId, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.rewards import Reward
from game_engine.domain.transitions import Continuing, Terminated
from policy_trajectories.builder import PolicyTrajectoriesBuilder
from policy_trajectories.validation import validate_trajectory

if TYPE_CHECKING:
    from policy_trajectories.base import TrajectoryPolicyFactory


def test_corruption_and_discontinuity_are_rejected() -> None:
    factories: PlayerPair[TrajectoryPolicyFactory[str]] = PlayerPair(
        ProbeFactory("left"), ProbeFactory("right")
    )
    artifact = PolicyTrajectoriesBuilder(GAME, factories, 2, 2, 9).build()
    records = artifact.history.snapshot()
    first = records[0].transition
    view = first.players.first
    corruptions = (
        replace(first, decision=DecisionId(SessionId(uuid4()), 1)),
        replace(first, decision=replace(first.decision, round_number=2)),
        replace(first, ending=Terminated()),
        replace(
            first,
            players=PlayerPair(replace(view, action="unknown"), first.players.second),
        ),
        replace(
            first,
            players=PlayerPair(replace(view, reward=Reward(10)), first.players.second),
        ),
        replace(
            first,
            players=PlayerPair(replace(view, before=view.after), first.players.second),
        ),
        replace(
            first,
            players=PlayerPair(view, replace(first.players.second, after=view.after)),
        ),
        replace(
            first,
            players=PlayerPair(replace(view, after=view.before), first.players.second),
        ),
    )
    for record in corruptions:
        with pytest.raises(ValueError):
            validate_trajectory(
                (MaterializedRound(record, Continuing()), *records[1:]),
                artifact.provenance,
            )
    for changed in (
        records[:-1],
        records + records[-1:],
        (records[1], records[0], *records[2:]),
        (records[0], records[0], *records[2:]),
    ):
        with pytest.raises(ValueError):
            validate_trajectory(changed, artifact.provenance)
    with pytest.raises(ValueError, match="boundary recipe"):
        validate_trajectory(
            (replace(records[0], boundary=RoundLimitReached()), *records[1:]),
            artifact.provenance,
        )
    with pytest.raises(ValueError, match="boundary recipe"):
        validate_trajectory(
            (*records[:1], replace(records[1], boundary=Continuing()), *records[2:]),
            artifact.provenance,
        )
    with pytest.raises(ValueError, match="unique"):
        replace(artifact.provenance, contexts=(artifact.provenance.contexts[0],) * 2)
    with pytest.raises(ValueError, match="seed plan"):
        replace(artifact.provenance, seed=10)
