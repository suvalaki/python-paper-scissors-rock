"""Explicit import blockers protect optional learning and UI dependency boundaries."""

import json
import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    "modules,blocked",
    [
        (
            (
                "rock_paper_scissors.settings",
                "rps_sarsa_policy.settings",
                "rps_q_learning_policy.frozen_settings",
            ),
            (
                "policy_training",
                "torch",
                "skrl",
                "numpy",
                "skrl_policy_support",
                "game_skrl",
                "game_pettingzoo",
            ),
        ),
        (
            (
                "rps_fixed_actions.settings",
                "rps_seeded_random_actions.settings",
                "rps_policy_trajectories.settings",
                "rps_stock_close_actions.settings",
            ),
            (
                "rock_paper_scissors",
                "policy_training",
                "torch",
                "skrl",
                "numpy",
                "game_skrl",
                "game_pettingzoo",
            ),
        ),
    ],
)
def test_components_import_when_unrelated_capabilities_are_blocked(
    modules: tuple[str, ...], blocked: tuple[str, ...]
) -> None:
    code = """
import importlib
import importlib.abc
import json
import sys
modules, blocked = json.loads(sys.argv[1])
class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in blocked:
            raise AssertionError('forbidden dependency: ' + fullname)
        return None
sys.meta_path.insert(0, Guard())
for module in modules:
    importlib.import_module(module)
"""
    result = subprocess.run(
        [sys.executable, "-I", "-c", code, json.dumps((modules, blocked))],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
