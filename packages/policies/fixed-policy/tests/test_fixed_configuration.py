"""Generic fixed policy settings construct policies without a console dependency."""

import subprocess
import sys
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, assert_type

import pytest
from pydantic import ValidationError

from fixed_policy.builder import FixedPolicyBuilder
from fixed_policy.settings import FixedPolicySettings
from game_engine.domain.choices import ChoiceCatalogue

if TYPE_CHECKING:
    from game_engine.contracts.policies.builders.base import PolicyBuilder


class Token(StrEnum):
    LEFT = "left"
    RIGHT = "right"


@dataclass(frozen=True)
class Observation:
    actions: tuple[Token, ...]


def test_typed_settings_and_builder_validate_catalogue() -> None:
    catalogue = ChoiceCatalogue(tuple(Token))
    settings = FixedPolicySettings[Token](choice=Token.RIGHT)
    builder: PolicyBuilder[Token] = settings
    action = builder.build(catalogue).choose(Observation(catalogue.actions))
    assert_type(action, Token)
    assert action is Token.RIGHT
    assert (
        FixedPolicyBuilder(Token.RIGHT)
        .build(catalogue, seed=10)
        .choose(Observation(catalogue.actions))
        is Token.RIGHT
    )
    with pytest.raises(ValueError, match="belong"):
        builder.build(ChoiceCatalogue((Token.LEFT,)))
    with pytest.raises(ValidationError):
        FixedPolicySettings[Token].model_validate({"choice": "unknown"})


def test_core_policy_and_builder_import_without_configuration_dependencies() -> None:
    project = Path(__file__).resolve().parents[1]
    packages = project.parents[1]
    script = (
        "import sys; sys.path[:0] = sys.argv[1:]; "
        "import fixed_policy.policy, fixed_policy.builder; "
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
