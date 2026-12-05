"""Construction uses declared settings and the import transaction, without learning."""

from collections.abc import Callable
from pathlib import Path

import pytest

from game_cli.library.creation.choice import ChoiceParameter
from game_cli.library.creation.models import ParameterValue, PolicyDraft
from game_engine.domain.identities import PlayerId
from policy_support.memory.limits import MAX_WINDOW
from policy_support.tabular.parameters import Algorithm
from rock_paper_scissors.cli import main
from rock_paper_scissors.experience.configuration import LibraryConfiguration
from rock_paper_scissors.experience.service import RpsExperience
from rock_paper_scissors.library.creation.identity import PolicyKind
from rock_paper_scissors.library.creation.schema import templates
from rock_paper_scissors.library.importer import RpsPolicyImporter
from rock_paper_scissors.library.repository import RpsPolicyLibrary
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rps_sarsa_policy.frozen_settings import RpsFrozenSarsaPolicySettings


def draft(kind: str, **values: str) -> PolicyDraft:
    return PolicyDraft(
        kind,
        "my-policy",
        "My configured policy",
        "",
        tuple(ParameterValue(name, value) for name, value in values.items()),
    )


def test_templates_cover_every_declared_policy_and_derive_scalar_choices() -> None:
    forms = {item.id: item for item in templates()}
    assert set(forms) == {kind.value for kind in PolicyKind}
    choice = forms["fixed"].parameters[0]
    assert isinstance(choice, ChoiceParameter)
    assert choice.choices == ("rock", "paper", "scissors") and choice.initial == ""
    assert (
        next(
            field for field in forms["sarsa"].parameters if field.name == "history"
        ).initial
        == "1"
    )
    assert "history" not in {field.name for field in forms["frozen-sarsa"].parameters}
    assert all(len(form.description) > 80 for form in forms.values())


@pytest.mark.parametrize("kind", tuple(PolicyKind))
def test_every_policy_can_be_previewed_saved_and_reloaded(
    tmp_path: Path,
    kind: PolicyKind,
    make_table: Callable[[Algorithm, PlayerId], Path],
) -> None:
    target = tmp_path / "policies.toml"
    target.write_text("# Keep this comment\nschema_version=1\n")
    service = RpsExperience(LibraryConfiguration(user_file=target))
    values: dict[str, str] = {}
    if kind is PolicyKind.FIXED:
        values["choice"] = "scissors"
    if kind in (PolicyKind.FROZEN_SARSA, PolicyKind.FROZEN_Q_LEARNING):
        algorithm = (
            Algorithm.SARSA if kind is PolicyKind.FROZEN_SARSA else Algorithm.Q_LEARNING
        )
        values["path"] = str(make_table(algorithm, PlayerId.SECOND))
    before = target.read_bytes()
    preview = service.policy_creator.preview(draft(kind.value, **values), target)
    assert target.read_bytes() == before
    assert preview.persistence.added == ("my-policy",)
    service.apply_import(preview.persistence)
    assert "Keep this comment" in target.read_text()
    loaded = RpsPolicyLibrary((target,)).describe("my-policy")
    assert loaded.kind == kind.value
    assert loaded.description == preview.policy.description
    assert loaded.configuration == preview.policy.configuration


@pytest.mark.parametrize(
    "kind,values",
    [
        ("fixed", {}),
        ("fixed", {"choice": "lizard"}),
        ("sarsa", {"history": "100"}),
        ("sarsa", {"epsilon": "NaN"}),
        ("context-matching", {"window": "2", "depth": "2"}),
        ("windowed-frequency", {"window": "0"}),
        ("mirror-last", {"unexpected": "1"}),
    ],
)
def test_invalid_construction_never_writes(
    tmp_path: Path, kind: str, values: dict[str, str]
) -> None:
    target = tmp_path / "policies.toml"
    service = RpsExperience(LibraryConfiguration(user_file=target))
    with pytest.raises(ValueError):
        service.policy_creator.preview(draft(kind, **values), target)
    assert not target.exists()


def test_duplicate_parameters_and_stale_preview_are_rejected(tmp_path: Path) -> None:
    target = tmp_path / "policies.toml"
    service = RpsExperience(LibraryConfiguration(user_file=target))
    duplicate = PolicyDraft(
        "sarsa",
        "my-policy",
        "My policy",
        "",
        (ParameterValue("history", "1"), ParameterValue("history", "2")),
    )
    with pytest.raises(ValueError, match="unique"):
        service.policy_creator.preview(duplicate, target)
    preview = service.policy_creator.preview(draft("fixed", choice="paper"), target)
    target.write_text("# Other edit\nschema_version=1\n")
    with pytest.raises(ValueError, match="changed"):
        service.apply_import(preview.persistence)
    assert target.read_text() == "# Other edit\nschema_version=1\n"


@pytest.mark.parametrize(
    "kind", ("windowed-frequency", "recency-weighted", "context-matching")
)
def test_unrepresentable_window_is_rejected_by_creation_and_direct_cli(
    tmp_path: Path, kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "policies.toml"
    monkeypatch.setenv("RPS_LIBRARY_USER_FILE", str(target))
    service = RpsExperience(LibraryConfiguration(user_file=target))
    with pytest.raises(ValueError):
        service.policy_creator.preview(draft(kind, window=str(MAX_WINDOW + 1)), target)
    assert (
        main(
            [
                "policies",
                "create",
                "--id",
                "too-large",
                "--label",
                "Too large",
                kind,
                "--window",
                str(MAX_WINDOW + 1),
            ]
        )
        == 2
    )
    assert main(["play", kind, "--window", str(MAX_WINDOW + 1)]) == 2
    assert not target.exists()


def test_cli_creates_source_free_recipes_with_constructed_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "policies.toml"
    monkeypatch.setenv("RPS_LIBRARY_USER_FILE", str(target))
    monkeypatch.setenv("SARSA_HISTORY", "3")
    args = [
        "--id",
        "my-sarsa",
        "--label",
        "My two-round SARSA",
        "sarsa",
        "--history",
        "2",
    ]
    assert main(["policies", "preview", *args]) == 0
    assert not target.exists()
    assert "history: 2" in capsys.readouterr().out
    assert main(["policies", "create", *args]) == 0
    library = RpsPolicyLibrary((target,))
    assert (
        dict(
            (item.name, item.value)
            for item in library.describe("my-sarsa").configuration
        )["history"]
        == "2"
    )
    assert (
        main(
            [
                "policies",
                "create",
                "--id",
                "default-sarsa",
                "--label",
                "Default",
                "sarsa",
            ]
        )
        == 0
    )
    assert (
        dict(
            (item.name, item.value)
            for item in RpsPolicyLibrary((target,))
            .describe("default-sarsa")
            .configuration
        )["history"]
        == "1"
    )


def test_cli_fixed_required_choice_is_not_supplied_by_ambient_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "policies.toml"
    monkeypatch.setenv("RPS_LIBRARY_USER_FILE", str(target))
    monkeypatch.setenv("FIXED_POLICY_CHOICE", "paper")
    assert (
        main(
            ["policies", "create", "--id", "fixed-new", "--label", "New fixed", "fixed"]
        )
        == 2
    )
    assert not target.exists()
    assert (
        main(
            [
                "policies",
                "create",
                "--id",
                "fixed-new",
                "--label",
                "New fixed",
                "fixed",
                "--choice",
                "scissors",
            ]
        )
        == 0
    )
    assert "choice: scissors" in RpsExperience(
        LibraryConfiguration(user_file=target)
    ).show_policy("fixed-new")


def test_replacement_preview_and_rich_descriptions_keep_user_notes(
    tmp_path: Path,
) -> None:
    target = tmp_path / "policies.toml"
    service = RpsExperience(LibraryConfiguration(user_file=target))
    definition = PolicyDraft(
        "fixed",
        "fixed-rock",
        "My replacement",
        "Practice opponent",
        (ParameterValue("choice", "paper"),),
    )
    preview = service.policy_creator.preview(definition, target)
    assert preview.persistence.replaced == ("fixed-rock",)
    assert "Practice opponent" in preview.policy.description
    assert "never learns" in preview.policy.description
    service.apply_import(preview.persistence)
    assert service.library.entry("fixed-rock").label == "My replacement"
    # Existing imports still share the same writer and target protection.
    with pytest.raises(ValueError, match="packaged"):
        RpsPolicyImporter(service.library).preview_entries(
            preview.persistence.entries,
            Path(__file__).parents[2] / "src/rock_paper_scissors/library/policies.toml",
        )


def test_direct_definition_preview_rebases_relative_artifact_paths(
    tmp_path: Path,
    make_table: Callable[[Algorithm, PlayerId], Path],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    table = make_table(Algorithm.SARSA, PlayerId.SECOND)
    monkeypatch.chdir(table.parent)
    entry = RpsPolicyEntry.model_validate(
        {
            "id": "relative-table",
            "label": "Relative table",
            "configuration": {"kind": "frozen-sarsa", "path": table.name},
        }
    )
    target = tmp_path / "another-directory/user.toml"
    importer = RpsPolicyImporter(RpsPolicyLibrary())
    preview = importer.preview_entries((entry,), target)
    library = importer.apply(preview)
    metadata = library.describe("relative-table").artifact
    assert metadata is not None and metadata.player is PlayerId.SECOND
    settings = library.definition("relative-table").configuration
    assert isinstance(settings, RpsFrozenSarsaPolicySettings)
    assert settings.path == table
