"""The shipped actors reproduce the training report from either game seat."""

from uuid import uuid4

import pytest

from game_engine.domain.decisions import JointAction
from game_engine.domain.feedback import RoundCompleted, SessionStarted
from game_engine.domain.identities import (
    DecisionId,
    PlayerId,
    SessionContext,
    SessionId,
)
from game_engine.domain.players import PlayerPair
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from rock_paper_scissors.library.repository import RpsPolicyLibrary
from rps_game_definition.game import STANDARD_GAME


@pytest.mark.parametrize("player", tuple(PlayerId))
@pytest.mark.parametrize(
    ("policy_id", "recorded_wins"), (("ppo-pretrained", 42), ("dqn-pretrained", 63))
)
def test_packaged_actor_replays_held_out_cycle(
    player: PlayerId, policy_id: str, recorded_wins: int
) -> None:
    actor = RpsPolicyLibrary().prepare(policy_id, player)
    (feedback,) = actor.feedback
    engine = MatrixEnvironment(ZeroSumMatrixRules(STANDARD_GAME))
    session = SessionId(uuid4())
    obs = engine.reset(SessionContext(session, 20000042)).for_player(player)
    feedback.receive(SessionStarted(session, player, obs))
    wins = 0
    for i in range(64):
        action = actor.policy.choose(obs)
        # The held-out seed starts the scripted opponent on rock.
        other = STANDARD_GAME.catalogue.actions[i % 3]
        choices = (
            PlayerPair(action, other)
            if player == PlayerId.FIRST
            else PlayerPair(other, action)
        )
        decision = DecisionId(session, i + 1)
        transition = engine.step(JointAction(decision, choices)).players.for_player(
            player
        )
        wins += int(transition.reward.value > 0)
        feedback.receive(RoundCompleted(decision, player, transition))
        obs = transition.after
    assert wins == recorded_wins
