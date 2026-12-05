"""CLI and TUI service operations share import state and file ordering."""

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from fixed_policy.settings import FixedPolicySettings
from game_engine.domain.identities import PlayerId
from policy_support.artifacts.models import InferenceArtifact, LearnerVersions
from policy_support.artifacts.tables import save_table
from policy_support.artifacts.text import TextActions
from policy_support.tabular.data import TableData
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.options import TablePolicyOptions
from policy_support.tabular.parameters import Algorithm, LearningParameters
from rock_paper_scissors.experience.configuration import LibraryConfiguration
from rock_paper_scissors.experience.parsing import parse, resolve_settings
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience
from rps_game_definition.game import STANDARD_GAME, Gesture

if TYPE_CHECKING:
    from game_cli.tui.shell.base import ApplicationService
    from rock_paper_scissors.library.schemas import RpsPolicyEntry


def manifest(identity: str, choice: str) -> str:
    return f'schema_version = 1\n[[policies]]\nid = "{identity}"\nlabel = "User policy"\n[policies.configuration]\nkind = "fixed"\nchoice = "{choice}"\n'


def test_explicit_user_file_order_is_preserved(tmp_path: Path) -> None:
    user, later = tmp_path / "user.toml", tmp_path / "later.toml"
    user.write_text(manifest("fixed-rock", "paper"))
    later.write_text(manifest("fixed-rock", "scissors"))
    configuration = LibraryConfiguration(files=(user, later), user_file=user)
    assert configuration.resolved_files() == (user, later)
    settings = RpsExperience(configuration).library.settings("fixed-rock")
    assert isinstance(settings, FixedPolicySettings)
    assert settings.choice is Gesture.SCISSORS


def test_validate_import_and_apply_share_the_existing_service(tmp_path: Path) -> None:
    source, target = tmp_path / "source.toml", tmp_path / "user.toml"
    source.write_text(manifest("new-policy", "paper"))
    service = RpsExperience(LibraryConfiguration(user_file=target))
    compatible: ApplicationService[Gesture, RpsPolicyEntry] = service
    assert compatible.import_target == target
    preview = compatible.preview_manifest(source, target)
    assert preview.added == ("new-policy",)
    assert not target.exists()
    compatible.apply_import(preview)
    assert target.exists()
    result = resolve_settings(
        parse(["policies", "show", "new-policy"]), service=service
    )
    assert isinstance(result, TextResult)
    assert "new-policy" in result.text
    assert "paper" in result.text
    service.reload()
    assert service.library.entry("new-policy").id == "new-policy"


def test_validate_table_is_non_mutating_then_import_uses_the_same_registration(
    tmp_path: Path,
) -> None:
    source, target = tmp_path / "table.json", tmp_path / "user.toml"
    options = TablePolicyOptions(history=0)
    metadata = TableMetadata(
        STANDARD_GAME,
        PlayerId.SECOND,
        options.space(STANDARD_GAME.catalogue).shape,
        options.objective,
    )
    artifact = InferenceArtifact(
        TableData(metadata, ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)), ((0, 0, 0), (0, 0, 0))),
        Algorithm.SARSA,
        LearningParameters(),
        LearnerVersions("fixture", "fixture", "fixture", "fixture"),
    )
    save_table(source, artifact, TextActions[Gesture]())
    service = RpsExperience(LibraryConfiguration(user_file=target))
    fields = [str(source), "--id", "trained", "--label", "Trained SARSA"]
    result = resolve_settings(
        parse(["policies", "validate-table", *fields]), service=service
    )
    assert isinstance(result, TextResult)
    assert "trained" in result.text
    assert not target.exists()
    with pytest.raises(ValueError, match="unknown policy ID"):
        service.library.entry("trained")
    resolve_settings(parse(["policies", "import", "table", *fields]), service=service)
    assert target.exists()
    assert service.library.entry("trained").kind == "frozen-sarsa"
