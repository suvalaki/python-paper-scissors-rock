"""Validated imports preserve existing state and register portable inference data."""

import json
import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest

from fixed_policy.settings import FixedPolicySettings
from game_cli.library.models import Ready
from game_engine.domain.identities import PlayerId
from policy_support.tabular.parameters import Algorithm
from rock_paper_scissors.library import writing
from rock_paper_scissors.library.importer import RpsPolicyImporter
from rock_paper_scissors.library.repository import RpsPolicyLibrary
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rps_game_definition.game import Gesture
from rps_sarsa_policy.frozen_settings import RpsFrozenSarsaPolicySettings


def test_import_adds_and_replaces_with_preview_then_reload(
    tmp_path: Path, make_manifest: Callable[[Path, tuple[RpsPolicyEntry, ...]], Path]
) -> None:
    source = make_manifest(
        tmp_path / "source.toml",
        (
            RpsPolicyEntry(
                id="fixed-rock",
                label="Replacement",
                configuration=FixedPolicySettings[Gesture](choice=Gesture.PAPER),
            ),
            RpsPolicyEntry(
                id="custom",
                label="Custom",
                configuration=FixedPolicySettings[Gesture](choice=Gesture.SCISSORS),
            ),
        ),
    )
    target = tmp_path / "user.toml"
    target.write_text("# Keep this comment\nschema_version=1\n")
    importer = RpsPolicyImporter(RpsPolicyLibrary())
    preview = importer.preview_manifest(source, target)
    assert preview.added == ("custom",)
    assert preview.replaced == ("fixed-rock",)
    assert "custom" not in target.read_text()
    result = importer.apply(preview)
    assert result.files[-1] == target
    assert result.entry("fixed-rock").label == "Replacement"
    assert result.entry("custom").label == "Custom"
    assert "# Keep this comment" in target.read_text()
    assert result.reload().entry("custom").id == "custom"


@pytest.mark.parametrize("algorithm", tuple(Algorithm))
def test_table_import_derives_algorithm_and_saved_history(
    tmp_path: Path,
    algorithm: Algorithm,
    make_table: Callable[[Algorithm, PlayerId], Path],
) -> None:
    table = make_table(algorithm, PlayerId.SECOND)
    target = tmp_path / "user.toml"
    importer = RpsPolicyImporter(RpsPolicyLibrary())
    before = table.read_bytes()
    preview = importer.preview_table(table, "trained", "My trained policy", target)
    assert not target.exists()
    result = importer.apply(preview)
    details = result.describe("trained")
    assert isinstance(details.availability, Ready)
    assert details.artifact is not None and details.artifact.history == 1
    assert details.artifact.algorithm is algorithm
    assert details.positions == (PlayerId.SECOND,)
    assert table.read_bytes() == before


def test_manifest_artifact_paths_are_resolved_from_import_source(
    tmp_path: Path,
    make_table: Callable[[Algorithm, PlayerId], Path],
    make_manifest: Callable[[Path, tuple[RpsPolicyEntry, ...]], Path],
) -> None:
    table = make_table(Algorithm.SARSA, PlayerId.SECOND)
    source = make_manifest(
        tmp_path / "source.toml",
        (
            RpsPolicyEntry(
                id="trained",
                label="Trained",
                configuration=RpsFrozenSarsaPolicySettings(path=Path(table.name)),
            ),
        ),
    )
    target = tmp_path / "nested" / "user.toml"
    importer = RpsPolicyImporter(RpsPolicyLibrary())
    result = importer.apply(importer.preview_manifest(source, target))
    assert result.describe("trained").artifact is not None
    settings = result.settings("trained")
    assert isinstance(settings, RpsFrozenSarsaPolicySettings)
    assert settings.path == table
    saved = tomllib.loads(target.read_text())
    relative = Path(saved["policies"][0]["configuration"]["path"])
    assert not relative.is_absolute()
    assert (target.parent / relative).resolve() == table


def test_invalid_artifact_and_stale_preview_leave_target_unchanged(
    tmp_path: Path, make_table: Callable[[Algorithm, PlayerId], Path]
) -> None:
    table = make_table(Algorithm.SARSA, PlayerId.SECOND)
    target = tmp_path / "user.toml"
    target.write_text("schema_version=1\n")
    importer = RpsPolicyImporter(RpsPolicyLibrary())
    preview = importer.preview_table(table, "trained", "Trained", target)
    original = target.read_bytes()
    data = json.loads(table.read_text())
    data["metadata"]["actions"] = ["paper", "rock", "scissors"]
    table.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        importer.apply(preview)
    assert target.read_bytes() == original
    table = make_table(Algorithm.SARSA, PlayerId.SECOND)
    preview = importer.preview_table(table, "trained", "Trained", target)
    target.write_text("# User edit\nschema_version=1\n")
    with pytest.raises(ValueError, match="changed"):
        importer.apply(preview)
    assert "# User edit" in target.read_text()


def test_failed_replace_preserves_target_and_removes_temporary_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    make_table: Callable[[Algorithm, PlayerId], Path],
) -> None:
    table = make_table(Algorithm.SARSA, PlayerId.SECOND)
    target = tmp_path / "user.toml"
    target.write_text("schema_version=1\n")
    importer = RpsPolicyImporter(RpsPolicyLibrary())
    preview = importer.preview_table(table, "trained", "Trained", target)

    def fail_replace(source: str | Path, destination: str | Path) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr(writing.os, "replace", fail_replace)
    with pytest.raises(OSError, match="replace failed"):
        importer.apply(preview)
    assert target.read_text() == "schema_version=1\n"
    assert set(tmp_path.iterdir()) == {table, target}


def test_import_preserves_nonfinal_source_order_and_validates_masked_entries(
    tmp_path: Path,
    make_manifest: Callable[[Path, tuple[RpsPolicyEntry, ...]], Path],
) -> None:
    a_entry = RpsPolicyEntry(
        id="custom",
        label="A",
        configuration=FixedPolicySettings[Gesture](choice=Gesture.ROCK),
    )
    b_entry = RpsPolicyEntry(
        id="custom",
        label="B",
        configuration=FixedPolicySettings[Gesture](choice=Gesture.PAPER),
    )
    target = make_manifest(tmp_path / "a.toml", (a_entry,))
    later = make_manifest(tmp_path / "b.toml", (b_entry,))
    source = make_manifest(
        tmp_path / "source.toml", (a_entry.model_copy(update={"label": "Imported A"}),)
    )
    library = RpsPolicyLibrary((target, later))
    importer = RpsPolicyImporter(library)
    preview = importer.preview_manifest(source, target)
    assert any("later configured manifest" in warning for warning in preview.warnings)
    result = importer.apply(preview)
    assert result.files == (target, later)
    assert result.entry("custom").label == "B"
    assert RpsPolicyLibrary((target, later)).entry("custom").label == "B"
    invalid = RpsPolicyEntry(
        id="custom",
        label="Invalid masked table",
        configuration=RpsFrozenSarsaPolicySettings(path=tmp_path / "absent.json"),
    )
    make_manifest(source, (invalid,))
    before = target.read_bytes()
    with pytest.raises(ValueError, match="does not exist"):
        importer.preview_manifest(source, target)
    assert target.read_bytes() == before
