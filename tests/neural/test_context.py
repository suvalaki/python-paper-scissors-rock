"""Exercise the ordinary RPS runtime with private outcomes and additional dataset context."""

import json
from dataclasses import dataclass, field
from typing import override
from uuid import uuid4

import pytest

from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import DecisionId, SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from neural.test_boundaries import isolated
from neural_policy_support.base import Inference
from neural_policy_support.context import ContextualPolicy
from neural_policy_support.observations import FeatureWindow
from rock_paper_scissors.cli import main
from rps_game_definition.game import STANDARD_GAME, Gesture
from rps_policy_support.contextual import DatasetContext, RpsContextDecision
from rps_policy_support.dataset_bindings import dataset_configuration
from rps_policy_support.input_settings import InputSettings


@dataclass
class Capture(Inference[FeatureWindow, int]):
    seen: list[FeatureWindow] = field(default_factory=list)

    @override
    def infer(self, observation: FeatureWindow, /) -> int:
        self.seen.append(observation)
        return 1


def test_repeated_choices_keep_the_same_context_and_only_committed_rounds_advance_it() -> (
    None
):
    examples = dataset_configuration("aapl-market-news").build().history.snapshot()[:2]
    contexts = tuple(example.observation for example in examples)
    network = Capture()
    projection = InputSettings(text_fields=()).projection()
    policy = ContextualPolicy(
        DatasetContext(contexts),
        RpsContextDecision(projection, network, STANDARD_GAME.catalogue.actions),
    )
    core = MatrixEnvironment(ZeroSumMatrixRules(STANDARD_GAME))
    session = SessionId(uuid4())
    views = core.reset(SessionContext(session))
    assert policy.choose(views.first) == policy.choose(views.first) == Gesture.PAPER
    assert network.seen[0] == network.seen[1] == projection.encode(contexts[0])
    record = core.step(
        JointAction(DecisionId(session, 1), PlayerPair(Gesture.PAPER, Gesture.ROCK))
    )
    assert record.players.first.reward.value == 1
    assert policy.choose(record.players.first.after) == Gesture.PAPER
    assert network.seen[-1] == projection.encode(contexts[1])


@pytest.mark.parametrize("policy", ("market-two-tower", "market-dqn"))
def test_named_context_model_uses_the_existing_cli_and_finite_dataset(
    policy: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        main(
            [
                "watch-context",
                "--policy",
                policy,
                "--start",
                "503",
                "--rounds",
                "5",
                "--format",
                "json",
            ]
        )
        == 0
    )
    report = json.loads(capsys.readouterr().out)
    assert report["completed_rounds"] == 2
    assert report["match"]["participants"]["first"]["id"] == policy


@pytest.mark.parametrize(
    ("policy", "unneeded"),
    (
        ("market-news", "deep_q_policy.torch"),
        ("market-dqn", "actor_critic_policy.torch"),
    ),
)
def test_context_inference_imports_neither_trainer_nor_other_algorithm(
    policy: str, unneeded: str
) -> None:
    isolated(
        f"""
from rock_paper_scissors.cli import main
assert main(['watch-context', '--policy', {policy!r}, '--start', '429', '--rounds', '1', '--pace', '0']) == 0
""",
        ("policy_training", "skrl", "game_skrl", "game_pettingzoo", unneeded),
    )
