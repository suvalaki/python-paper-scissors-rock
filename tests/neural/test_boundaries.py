"""Verify optional imports in fresh interpreters and enforce dependency direction."""

import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def isolated(code: str, blocked: tuple[str, ...]) -> None:
    guard = """
import importlib.abc
import json
import sys
blocked = json.loads(sys.argv[1])
class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if any(fullname == name or fullname.startswith(name + '.') for name in blocked):
            raise AssertionError('unexpected dependency: ' + fullname)
        return None
sys.meta_path.insert(0, Guard())
"""
    result = subprocess.run(
        [sys.executable, "-I", "-c", guard + code, json.dumps(blocked)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_settings_catalogues_datasets_and_help_without_learning_frameworks() -> None:
    isolated(
        """
from actor_critic_policy import ModelKind
from actor_critic_policy.config import TrainingConfig
from deep_q_policy.config import DqnConfig
from rps_ppo_policy.instances import named_policies
from rps_dqn_policy.instances import named_policy
from aapl_market_news.settings import AaplMarketNewsSettings
from rps_policy_support.neural import RpsNetworkPolicy
from rock_paper_scissors.library.repository import RpsPolicyLibrary
from policy_training.cli import main
from policy_training.neural.tasks import task_names
assert len(named_policies()) == 4
assert named_policy().id == 'market-dqn'
assert len(AaplMarketNewsSettings().builder().build().history.snapshot()) == 506
RpsPolicyLibrary()
assert 'market-two-tower' in task_names()
try:
    main(['--help'])
except SystemExit as result:
    assert result.code == 0
""",
        (
            "torch",
            "numpy",
            "skrl",
            "skrl_policy_support",
            "game_skrl",
            "pettingzoo",
            "game_pettingzoo",
            "neural_policy_support.torch",
            "actor_critic_policy.torch",
            "deep_q_policy.torch",
        ),
    )


def test_numeric_ppo_loads_only_its_selected_backend_and_encoder() -> None:
    isolated(
        """
from actor_critic_policy import ModelKind, build_model
model = build_model(ModelKind.NUMERIC_MLP, 2, 3, action_count=5, width=8)
assert model.action_count == 5
assert next(model.parameters()).device.type == 'cpu'
assert 'neural_policy_support.torch.encoders.two_tower' not in sys.modules
assert 'neural_policy_support.torch.encoders.news_fusion' not in sys.modules
""",
        ("deep_q_policy.torch", "skrl", "policy_training", "aapl_market_news"),
    )


def test_dqn_training_does_not_import_ppo_or_tabular_backends() -> None:
    isolated(
        """
from tempfile import TemporaryDirectory
from pathlib import Path
from policy_training.neural.value_learning.experiment import run_dqn
with TemporaryDirectory() as directory:
    report = run_dqn('rps-dqn', Path(directory), 1, 11, 8)
    assert report.training.steps == 64
""",
        ("actor_critic_policy.torch", "skrl", "skrl_policy_support", "game_skrl"),
    )


@pytest.mark.parametrize(
    "relative",
    (
        "packages/neural-policy-support",
        "packages/policies/actor-critic-policy",
        "packages/policies/deep-q-policy",
        "apps/rock-paper-scissors/policies/ppo-policy",
        "apps/rock-paper-scissors/policies/dqn-policy",
        "packages/datasets/daily-market-news",
        "apps/rock-paper-scissors/datasets/aapl-market-news",
        "packages/datasets/market-direction-examples",
        "packages/policy-training",
    ),
)
def test_lightweight_distributions_do_not_require_a_tensor_framework(
    relative: str,
) -> None:
    document = tomllib.loads((ROOT / relative / "pyproject.toml").read_text())
    heavy = {"torch", "skrl", "skrl-policy-support", "game-skrl"}
    dependencies = document["project"]["dependencies"]
    assert (
        not {value.split("[")[0].split("=")[0].split(">")[0] for value in dependencies}
        & heavy
    )


def test_shared_neural_support_does_not_depend_on_app_or_trainer() -> None:
    document = tomllib.loads(
        (ROOT / "packages/neural-policy-support/pyproject.toml").read_text()
    )
    requirements = tuple(document["project"]["dependencies"])
    assert not any(
        item.startswith(
            ("rps-", "aapl-", "policy-training", "actor-critic-policy", "deep-q-policy")
        )
        for item in requirements
    )
    assert not (ROOT / "packages/backends").exists()
    assert not (ROOT / "packages/ticker-support").exists()
    assert {path.name for path in (ROOT / "apps").iterdir()} == {"rock-paper-scissors"}
