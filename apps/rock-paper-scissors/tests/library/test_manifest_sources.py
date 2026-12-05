"""File-backed recipes use declared data while direct settings keep env support."""

from collections.abc import Callable
from pathlib import Path

import pytest
import tomlkit

from fixed_policy.settings import FixedPolicySettings
from game_engine.domain.identities import PlayerId
from policy_support.tabular.parameters import Algorithm
from random_policy.settings import RandomPolicySettings
from rock_paper_scissors.library.importer import RpsPolicyImporter
from rock_paper_scissors.library.manifest_settings.base import InitOnlySettings
from rock_paper_scissors.library.repository import RpsPolicyLibrary
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rps_game_definition.game import Gesture
from rps_q_learning_policy.frozen_settings import RpsFrozenQLearningPolicySettings
from rps_sarsa_policy.frozen_settings import RpsFrozenSarsaPolicySettings
from rps_sarsa_policy.settings import RpsSarsaPolicySettings
from windowed_frequency_policy.settings import WindowedFrequencyPolicySettings


def test_packaged_recipes_ignore_ambient_policy_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SARSA_HISTORY", "2")
    monkeypatch.setenv("SARSA_EPSILON", "0.8")
    monkeypatch.setenv("WINDOWED_FREQUENCY_WINDOW", "99")
    monkeypatch.setenv("RANDOM_POLICY_SEED", "456")
    library = RpsPolicyLibrary()
    sarsa = library.settings("sarsa-standard")
    windowed = library.settings("windowed-frequency")
    random = library.settings("random")
    assert isinstance(sarsa, RpsSarsaPolicySettings)
    assert isinstance(windowed, WindowedFrequencyPolicySettings)
    assert isinstance(random, RandomPolicySettings)
    assert (sarsa.history, sarsa.epsilon) == (1, 0.1)
    assert windowed.window == 20
    assert random.seed is None
    assert isinstance(sarsa, InitOnlySettings)


@pytest.mark.parametrize(
    "variable",
    [
        "SARSA_HISTORY",
        "Q_LEARNING_HISTORY",
        "WINDOWED_FREQUENCY_WINDOW",
        "RANDOM_POLICY_SEED",
    ],
)
def test_invalid_ambient_values_cannot_break_packaged_library(
    variable: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(variable, "not-an-integer")
    assert len(RpsPolicyLibrary().entries) == 16


def test_missing_required_choice_is_not_filled_from_environment_during_load_or_import(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FIXED_POLICY_CHOICE", "paper")
    source = tmp_path / "missing-choice.toml"
    source.write_text(
        'schema_version=1\n[[policies]]\nid="incomplete"\nlabel="Incomplete fixed recipe"\n[policies.configuration]\nkind="fixed"\n'
    )
    with pytest.raises(ValueError, match="choice"):
        RpsPolicyLibrary((source,))
    importer = RpsPolicyImporter(RpsPolicyLibrary())
    target = tmp_path / "user.toml"
    with pytest.raises(ValueError, match="choice"):
        importer.preview_manifest(source, target)
    assert not target.exists()


def test_explicit_manifest_fields_and_declared_defaults_are_authoritative(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FIXED_POLICY_CHOICE", "paper")
    monkeypatch.setenv("SARSA_HISTORY", "5")
    source = tmp_path / "explicit.toml"
    source.write_text(
        'schema_version=1\n[[policies]]\nid="custom-fixed"\nlabel="Fixed rock"\n[policies.configuration]\nkind="fixed"\nchoice="rock"\n[[policies]]\nid="custom-sarsa"\nlabel="SARSA"\n[policies.configuration]\nkind="sarsa"\nepsilon=0.25\n'
    )
    library = RpsPolicyLibrary((source,))
    fixed = library.settings("custom-fixed")
    sarsa = library.settings("custom-sarsa")
    assert isinstance(fixed, FixedPolicySettings)
    assert isinstance(sarsa, RpsSarsaPolicySettings)
    assert fixed.choice is Gesture.ROCK
    assert (sarsa.history, sarsa.epsilon) == (1, 0.25)


@pytest.mark.parametrize("algorithm", tuple(Algorithm))
def test_artifact_import_allocation_defaults_ignore_frozen_policy_environment(
    tmp_path: Path,
    make_table: Callable[[Algorithm, PlayerId], Path],
    monkeypatch: pytest.MonkeyPatch,
    algorithm: Algorithm,
) -> None:
    prefix = "FROZEN_SARSA_" if algorithm is Algorithm.SARSA else "FROZEN_Q_LEARNING_"
    monkeypatch.setenv(prefix + "MAX_BYTES", "1")
    monkeypatch.setenv(prefix + "MAX_ENTRIES", "1")
    table = make_table(algorithm, PlayerId.SECOND)
    importer = RpsPolicyImporter(RpsPolicyLibrary())
    preview = importer.preview_table(
        table, "trained", "Trained", tmp_path / "user.toml"
    )
    settings = preview.entries[0].configuration
    assert isinstance(
        settings, (RpsFrozenSarsaPolicySettings, RpsFrozenQLearningPolicySettings)
    )
    assert isinstance(settings, InitOnlySettings)
    assert settings.max_bytes == 64 * 1024 * 1024
    assert settings.max_entries == 1_000_000
    result = importer.apply(preview)
    assert result.describe("trained").artifact is not None


def test_direct_policy_settings_keep_their_environment_sources(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FIXED_POLICY_CHOICE", "paper")
    monkeypatch.setenv("SARSA_HISTORY", "2")
    monkeypatch.setenv("WINDOWED_FREQUENCY_WINDOW", "99")
    monkeypatch.setenv("RANDOM_POLICY_SEED", "456")
    assert FixedPolicySettings[Gesture]().choice is Gesture.PAPER
    assert RpsSarsaPolicySettings().history == 2
    assert WindowedFrequencyPolicySettings[Gesture]().window == 99
    assert RandomPolicySettings[Gesture]().seed == 456
    supplied = RpsSarsaPolicySettings(history=3)
    entry = RpsPolicyEntry(
        id="supplied", label="Supplied settings", configuration=supplied
    )
    assert isinstance(entry.configuration, RpsSarsaPolicySettings)
    assert entry.configuration.history == 3


@pytest.mark.parametrize(
    "name,value",
    [
        ("_env_prefix", "ISOLATED_NO_MATCH_"),
        ("_env_file", "__nonexistent_manifest_env__.env"),
        ("_env_file_encoding", "utf-8"),
        ("_env_ignore_empty", True),
        ("_env_nested_delimiter", "__"),
        ("_secrets_dir", "__nonexistent_manifest_secrets__"),
        ("_cli_parse_args", False),
        ("_case_sensitive", True),
        ("unknown_option", "invalid"),
    ],
)
def test_manifest_rejects_settings_constructor_controls_before_initialization(
    tmp_path: Path, name: str, value: object
) -> None:
    source = tmp_path / "controls.toml"
    payload = {
        "schema_version": 1,
        "policies": [
            {
                "id": "controlled",
                "label": "Controlled",
                "configuration": {"kind": "random", name: value},
            }
        ],
    }
    source.write_text(tomlkit.dumps(payload))
    with pytest.raises(ValueError, match="unknown configuration fields"):
        RpsPolicyLibrary((source,))
    target = tmp_path / "user.toml"
    with pytest.raises(ValueError, match="unknown configuration fields"):
        RpsPolicyImporter(RpsPolicyLibrary()).preview_manifest(source, target)
    assert not target.exists()


def test_manifest_rejects_a_field_from_a_different_policy_type(tmp_path: Path) -> None:
    source = tmp_path / "wrong-fields.toml"
    source.write_text(
        'schema_version=1\n[[policies]]\nid="fixed"\nlabel="Fixed"\n[policies.configuration]\nkind="fixed"\nchoice="rock"\nseed=17\n'
    )
    with pytest.raises(
        ValueError, match="unknown configuration fields for fixed: seed"
    ):
        RpsPolicyLibrary((source,))
