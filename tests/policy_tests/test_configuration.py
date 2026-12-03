"""Policies own validated, frozen settings and framework-free typed builders."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING, assert_type

import pytest
from pydantic import ValidationError

from context_matching_policy.builder import ContextMatchingPolicyBuilder
from context_matching_policy.settings import ContextMatchingPolicySettings
from game_engine.domain.feedback import SessionStarted
from game_engine.domain.identities import PlayerId, SessionContext
from game_engine.domain.state import MatrixObservation
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_support.base import HistoryPolicy
from recency_weighted_policy.builder import RecencyWeightedPolicyBuilder
from recency_weighted_policy.settings import RecencyWeightedPolicySettings
from windowed_frequency_policy.builder import WindowedFrequencyPolicyBuilder
from windowed_frequency_policy.settings import WindowedFrequencyPolicySettings

from .cases import SETTINGS
from .support import CATALOGUE, SESSION, SPECIFICATION

if TYPE_CHECKING:
    from policy_support.builders.base import HistoryPolicyBuilder
    from policy_support.settings.base import HistoryPolicySettings


@pytest.mark.parametrize("settings", SETTINGS)
def test_settings_preserve_generic_contract_and_freeze(
    settings: HistoryPolicySettings[int],
) -> None:
    builder: HistoryPolicyBuilder[int] = settings
    policy = builder.build(CATALOGUE, seed=3)
    assert_type(policy, HistoryPolicy[int])
    environment = MatrixEnvironment(ZeroSumMatrixRules(SPECIFICATION))
    view = environment.reset(SessionContext(SESSION)).first
    assert_type(view, MatrixObservation[int])
    policy.receive(SessionStarted(SESSION, PlayerId.FIRST, view))
    action = policy.choose(view)
    assert_type(action, int)
    assert action == 0
    attribute = "kind"
    with pytest.raises(ValidationError, match="frozen"):
        setattr(settings, attribute, "invalid")
    with pytest.raises(ValidationError):
        type(settings).model_validate({"unknown": "setting"})
    restored = type(settings).model_validate_json(settings.model_dump_json())
    assert type(restored) is type(settings)
    assert restored == settings


@pytest.mark.parametrize("invalid", [0, -1, True])
def test_invalid_window_is_rejected_by_builders_and_settings(invalid: int) -> None:
    for builder in (
        WindowedFrequencyPolicyBuilder[int](window=invalid),
        RecencyWeightedPolicyBuilder[int](window=invalid),
    ):
        with pytest.raises(ValueError, match="window"):
            builder.build(CATALOGUE)
    for model in (
        WindowedFrequencyPolicySettings[int],
        RecencyWeightedPolicySettings[int],
    ):
        with pytest.raises(ValidationError):
            model.model_validate({"window": invalid})


@pytest.mark.parametrize(
    "values",
    [
        {"window": 1},
        {"depth": 0},
        {"minimum_support": 0},
        {"window": 4, "depth": 4},
        {"window": True},
        {"depth": True},
        {"minimum_support": True},
    ],
)
def test_context_settings_reject_invalid_memory_and_support(
    values: dict[str, int],
) -> None:
    with pytest.raises(ValidationError):
        ContextMatchingPolicySettings[int].model_validate(values)
    with pytest.raises(ValueError):
        ContextMatchingPolicyBuilder[int](
            window=values.get("window", 100),
            depth=values.get("depth", 3),
            minimum_support=values.get("minimum_support", 2),
        ).build(CATALOGUE)


def test_policy_environment_settings_and_context_arguments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("WINDOWED_FREQUENCY_WINDOW", "4")
    assert WindowedFrequencyPolicySettings[int]().window == 4
    assert WindowedFrequencyPolicySettings[int](window=2).window == 2
    context = ContextMatchingPolicySettings[int](window=8, depth=2, minimum_support=1)
    assert context.build(CATALOGUE)._window == 8
    assert context.build(CATALOGUE)._depth == 2
    assert context.build(CATALOGUE)._minimum_support == 1


def test_core_imports_without_settings_or_application_dependencies() -> None:
    root = Path(__file__).resolve().parents[2]
    projects = tuple(
        project
        for project in (root / "packages/policies").iterdir()
        if project.is_dir() and (project / "pyproject.toml").exists()
    )
    script = (
        "import sys; sys.path[:0] = sys.argv[1:]; "
        "import mirror_last_policy.builder; "
        "import counter_last_policy.builder; "
        "import win_stay_lose_counter_policy.builder; "
        "import imitate_winner_policy.builder; "
        "import cumulative_frequency_policy.builder; "
        "import windowed_frequency_policy.builder; "
        "import recency_weighted_policy.builder; "
        "import outcome_conditioned_policy.builder; "
        "import transition_response_policy.builder; "
        "import context_matching_policy.builder; "
        "assert 'pydantic' not in sys.modules; "
        "assert 'pydantic_settings' not in sys.modules; "
        "assert 'game_cli' not in sys.modules; "
        "assert 'numpy' not in sys.modules"
    )
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-c",
            script,
            str(root / "packages/game-engine/src"),
            str(root / "packages/policy-support/src"),
            *(str(project / "src") for project in projects),
        ],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
