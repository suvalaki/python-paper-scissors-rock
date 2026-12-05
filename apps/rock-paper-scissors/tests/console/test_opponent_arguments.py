"""Named selection and inline configuration use the same typed match service."""

from pathlib import Path

import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsError

from game_cli.experience.models import PolicyIdentity
from rock_paper_scissors.experience.legacy import LegacyPreparedMatch
from rock_paper_scissors.experience.parsing import parse, resolve
from rock_paper_scissors.experience.results import MatchResult, TextResult
from rock_paper_scissors.library.creation.identity import PolicyKind


@pytest.fixture(autouse=True)
def isolated_library(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RPS_LIBRARY_FILES", "[]")
    monkeypatch.setenv("RPS_LIBRARY_USER_FILE", str(tmp_path / "user.toml"))


@pytest.mark.parametrize("name", ["fixed-rock", "Always rock"])
def test_opponent_accepts_id_or_quoted_display_name(name: str) -> None:
    result = resolve(["play", name, "--rounds", "2"])
    assert isinstance(result, MatchResult)
    identity = result.match.information.participants.second
    assert isinstance(identity, PolicyIdentity)
    assert (
        identity.id == "fixed-rock" and result.match.information.duration == "2 rounds"
    )


@pytest.mark.parametrize("kind", tuple(PolicyKind))
def test_inline_configuration_keeps_the_concrete_policy_type(kind: PolicyKind) -> None:
    options: list[str] = []
    if kind is PolicyKind.FIXED:
        options = ["--choice", "paper"]
    if kind in (PolicyKind.FROZEN_SARSA, PolicyKind.FROZEN_Q_LEARNING):
        options = ["--path", "table.json"]
    settings = parse(["play", "--policy", kind.value, "--", *options])
    assert settings.play is not None
    configured = settings.play.configured_policy
    assert configured is not None and configured.kind == kind.value
    assert not Path("user.toml").exists()


@pytest.mark.parametrize("name", ["fixed-rock", "from-library"])
def test_inline_policy_overrides_named_selection_without_writing(
    tmp_path: Path,
    name: str,
) -> None:
    result = resolve(
        [
            "play",
            name,
            "--rounds",
            "2",
            "--policy",
            "fixed",
            "--",
            "--choice",
            "paper",
        ]
    )
    assert isinstance(result, MatchResult)
    assert isinstance(result.match, LegacyPreparedMatch)
    assert result.match.command.opponent.kind == "fixed"
    assert result.match.command.opponent.model_dump()["choice"] == "paper"
    assert result.match.information.duration == "2 rounds"
    assert not (tmp_path / "user.toml").exists()


def test_delimiter_preserves_separate_session_and_policy_seeds() -> None:
    result = resolve(
        [
            "play",
            "--seed",
            "42",
            "--rounds",
            "1",
            "--policy",
            "random",
            "--",
            "--seed",
            "0",
        ]
    )
    assert isinstance(result, MatchResult)
    assert isinstance(result.match, LegacyPreparedMatch)
    assert result.match.command.seed == 42
    assert result.match.command.opponent.model_dump()["seed"] == 0


def test_inline_settings_use_declared_defaults_and_not_named_recipe_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SARSA_HISTORY", "3")
    settings = parse(["play", "--policy", "sarsa", "--", "--history", "2"])
    assert settings.play is not None and settings.play.configured_policy is not None
    assert settings.play.configured_policy.model_dump()["history"] == 2
    defaults = parse(["play", "--policy", "sarsa"])
    assert defaults.play is not None and defaults.play.configured_policy is not None
    assert defaults.play.configured_policy.model_dump()["history"] == 1


def test_manifest_is_last_and_shared_with_query_commands(tmp_path: Path) -> None:
    user, extra = tmp_path / "user.toml", tmp_path / "extra policies.toml"
    user.write_text(
        'schema_version=1\n[[policies]]\nid="fixed-rock"\nlabel="User rock"\n[policies.configuration]\nkind="fixed"\nchoice="paper"\n'
    )
    extra.write_text(
        'schema_version=1\n[[policies]]\nid="fixed-rock"\nlabel="Team scissors"\n[policies.configuration]\nkind="fixed"\nchoice="scissors"\n'
    )
    before = user.read_bytes(), extra.read_bytes()
    result = resolve(["play", "Team scissors", "--policy-manifest", str(extra)])
    assert isinstance(result, MatchResult)
    assert result.match.information.participants.second.label == "Team scissors"
    query = resolve(["--policy-manifest", str(extra), "policies", "show", "fixed-rock"])
    assert isinstance(query, TextResult) and "Team scissors" in query.text
    assert (user.read_bytes(), extra.read_bytes()) == before


def test_duplicate_display_names_need_an_id(tmp_path: Path) -> None:
    manifest = tmp_path / "user.toml"
    manifest.write_text(
        'schema_version=1\n[[policies]]\nid="one"\nlabel="Duplicate"\n[policies.configuration]\nkind="random"\n[[policies]]\nid="two"\nlabel="Duplicate"\n[policies.configuration]\nkind="random"\n'
    )
    with pytest.raises(SettingsError, match=r"ambiguous.*one, two"):
        resolve(["play", "Duplicate"])
    result = resolve(["play", "one"])
    assert isinstance(result, MatchResult)


@pytest.mark.parametrize(
    "name", ["fixed", "sarsa", "random-from-library", "from-library"]
)
def test_library_id_takes_precedence_over_bare_compatibility_name(
    tmp_path: Path, name: str
) -> None:
    extra = tmp_path / "extra.toml"
    extra.write_text(
        f'schema_version=1\n[[policies]]\nid="{name}"\nlabel="Named override"\n[policies.configuration]\nkind="fixed"\nchoice="paper"\n'
    )
    result = resolve(["play", name, "--policy-manifest", str(extra)])
    assert isinstance(result, MatchResult)
    assert result.match.information.participants.second.label == "Named override"


@pytest.mark.parametrize(
    "args",
    [
        ["play"],
        ["play", "missing"],
        ["play", "fixed-rock", "--typo", "1"],
        ["play", "fixed-rock", "--", "--choice", "rock"],
        ["play", "--policy", "does-not-exist"],
        ["play", "--policy", "fixed"],
        ["play", "--policy", "fixed", "--choice", "rock"],
        ["play", "--policy", "fixed", "--", "--choice", "lizard"],
        ["play", "--policy", "sarsa", "--", "--history", "-1"],
        ["play", "--policy", "sarsa", "--", "--rounds", "1"],
        ["play", "random-from-library", "--", "--nonsense"],
        ["play", "from-library", "--policy", "random", "--", "--nonsense"],
        ["policies", "list", "--", "--history", "2"],
        ["play", "fixed-rock", "--policy-manifest", "missing.toml"],
    ],
)
def test_invalid_requests_fail_without_starting_a_match(args: list[str]) -> None:
    with pytest.raises((SettingsError, ValidationError)):
        resolve(args)


def test_legacy_named_random_id_still_selects_the_library_recipe(
    tmp_path: Path,
) -> None:
    manifest = tmp_path / "user.toml"
    manifest.write_text(
        'schema_version=1\n[[policies]]\nid="random"\nlabel="Actually fixed"\n[policies.configuration]\nkind="fixed"\nchoice="paper"\n'
    )
    result = resolve(["play", "from-library", "--policy", "random"])
    assert isinstance(result, MatchResult)
    assert result.match.information.participants.second.label == "Actually fixed"
