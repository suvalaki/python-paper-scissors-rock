"""Policy-owned configuration and construction are independent of any game UI."""

import subprocess
import sys
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, assert_type

import pytest
from pydantic import ValidationError

from game_engine.domain.choices import ChoiceCatalogue
from random_policy.builder import RandomPolicyBuilder
from random_policy.settings import RandomPolicySettings

if TYPE_CHECKING:
    from game_engine.contracts.policies.builders.base import PolicyBuilder


class Token(StrEnum):
    FIRST = "first"
    SECOND = "second"
    THIRD = "third"


@dataclass(frozen=True)
class Observation:
    actions: tuple[Token, ...]


def test_library_settings_preserve_action_type_and_seed_precedence() -> None:
    catalogue = ChoiceCatalogue(tuple(Token))
    observation = Observation(catalogue.actions)
    settings = RandomPolicySettings[Token](seed=0)
    configured: PolicyBuilder[Token] = settings
    built = configured.build(catalogue, seed=999)
    reference = RandomPolicyBuilder[Token](seed=0).build(catalogue)
    action = built.choose(observation)
    assert_type(action, Token)
    assert action == reference.choose(observation)
    assert [built.choose(observation) for _ in range(50)] == [
        reference.choose(observation) for _ in range(50)
    ]
    fallback = RandomPolicySettings[Token](seed=None).build(catalogue, seed=42)
    expected = RandomPolicySettings[Token](seed=42).build(catalogue)
    assert [fallback.choose(observation) for _ in range(50)] == [
        expected.choose(observation) for _ in range(50)
    ]


def test_each_build_owns_an_independent_stream() -> None:
    catalogue = ChoiceCatalogue(tuple(Token))
    observation = Observation(catalogue.actions)
    builder = RandomPolicyBuilder[Token](seed=3)
    busy, independent = builder.build(catalogue), builder.build(catalogue)
    expected = RandomPolicyBuilder[Token](seed=3).build(catalogue)
    for _ in range(30):
        for _ in range(5):
            busy.choose(observation)
        assert independent.choose(observation) == expected.choose(observation)


def test_policy_environment_configuration_and_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RANDOM_POLICY_SEED", "8")
    assert RandomPolicySettings[Token]().seed == 8
    assert RandomPolicySettings[Token](seed=0).seed == 0
    with pytest.raises(ValidationError):
        RandomPolicySettings[Token](seed=-1)
    with pytest.raises(ValueError):
        RandomPolicyBuilder[Token](seed=-1)
    with pytest.raises(ValueError):
        RandomPolicyBuilder[Token]().build(ChoiceCatalogue(tuple(Token)), seed=-1)


def test_core_policy_and_builder_import_without_configuration_dependencies() -> None:
    project = Path(__file__).resolve().parents[1]
    packages = project.parents[1]
    script = (
        "import sys; sys.path[:0] = sys.argv[1:]; "
        "import random_policy.policy, random_policy.builder; "
        "assert 'pydantic' not in sys.modules; "
        "assert 'game_cli' not in sys.modules"
    )
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-c",
            script,
            str(packages / "game-engine" / "src"),
            str(project / "src"),
        ],
        text=True,
        capture_output=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
