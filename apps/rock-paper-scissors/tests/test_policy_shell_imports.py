"""Import widgets validate through the same service and update the visible library."""

import asyncio
import json
from pathlib import Path

from shell_tests.support import click, shell
from textual.widgets import Button, Input

from game_cli.tui.shell.import_screen import ImportScreen
from game_cli.tui.shell.library import LibraryScreen
from game_cli.tui.shell.reports import ReportScreen
from game_engine.domain.identities import PlayerId
from policy_support.artifacts.models import InferenceArtifact, LearnerVersions
from policy_support.artifacts.tables import save_table
from policy_support.artifacts.text import TextActions
from policy_support.tabular.data import TableData
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.options import TablePolicyOptions
from policy_support.tabular.parameters import Algorithm, LearningParameters
from rps_game_definition.game import STANDARD_GAME, Gesture


def write_table(path: Path) -> None:
    options = TablePolicyOptions(history=0)
    metadata = TableMetadata(
        STANDARD_GAME,
        PlayerId.SECOND,
        options.space(STANDARD_GAME.catalogue).shape,
        options.objective,
    )
    table = TableData(
        metadata, ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)), ((0, 0, 0), (0, 0, 0))
    )
    save_table(
        path,
        InferenceArtifact(
            table,
            Algorithm.SARSA,
            LearningParameters(),
            LearnerVersions("fixture", "fixture", "fixture", "fixture"),
        ),
        TextActions[Gesture](),
    )


def test_manifest_import_preview_edits_and_library_refresh(tmp_path: Path) -> None:
    source = tmp_path / "source.toml"
    source.write_text(
        'schema_version=1\n[[policies]]\nid="custom-rock"\nlabel="Custom rock"\n'
        '[policies.configuration]\nkind="fixed"\nchoice="rock"\n'
    )

    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(110, 40)) as pilot:
            await click(pilot, "#policies")
            assert isinstance(app.screen, LibraryScreen)
            count = app.screen.table.row_count
            await click(pilot, "#import-policy")
            assert isinstance(app.screen, ImportScreen)
            screen = app.screen
            screen.query_one("#import-source", Input).value = str(source)
            await pilot.pause(0.35)
            await click(pilot, "#validate-manifest")
            assert screen.preview is not None
            assert "custom-rock" in str(screen.message.content)
            assert not screen.query_one("#apply-import", Button).disabled
            assert not app.service.import_target.exists()
            screen.query_one("#import-source", Input).value = str(
                tmp_path / "missing.toml"
            )
            await pilot.pause(0.35)
            assert screen.preview is None
            assert screen.query_one("#apply-import", Button).disabled
            await click(pilot, "#validate-manifest")
            assert "Cannot import" in str(screen.message.content)
            screen.query_one("#import-source", Input).value = str(source)
            await pilot.pause(0.35)
            await click(pilot, "#validate-manifest")
            await click(pilot, "#apply-import")
            assert app.service.import_target.exists()
            assert app.service.library.entry("custom-rock").label == "Custom rock"
            await click(pilot, "#back")
            assert isinstance(app.screen, LibraryScreen)
            assert app.screen.table.row_count == count + 1

    asyncio.run(run())


def test_saved_table_import_validates_without_loading_a_learner(tmp_path: Path) -> None:
    source = tmp_path / "table.json"
    write_table(source)

    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(110, 40)) as pilot:
            await click(pilot, "#import-policy")
            assert isinstance(app.screen, ImportScreen)
            screen = app.screen
            screen.query_one("#import-source", Input).value = str(source)
            screen.query_one("#import-id", Input).value = "trained"
            screen.query_one("#import-label", Input).value = "Trained SARSA"
            await pilot.pause()
            await click(pilot, "#validate-table")
            assert screen.preview is not None
            assert not app.service.import_target.exists()
            await click(pilot, "#apply-import")
            description = app.service.library.describe("trained")
            assert (
                description.artifact is not None and description.artifact.history == 0
            )
            assert description.kind == "frozen-sarsa"

    asyncio.run(run())


def test_report_view_handles_errors_and_reads_an_existing_diagnostic(
    tmp_path: Path,
) -> None:
    source = tmp_path / "diagnostic.json"
    source.write_text(
        json.dumps(
            {
                "workload": {
                    "rounds": 1,
                    "choices": 3,
                    "seed": 1,
                    "sample_limit": 1,
                    "history_window": 1,
                },
                "git_revision": "fixture-revision",
                "source_sha256": "fixture-source",
                "operations": [],
                "application_operations": [],
                "history_memory": [],
            }
        )
    )

    async def run() -> None:
        app = shell(tmp_path)
        async with app.run_test(size=(110, 40)) as pilot:
            await click(pilot, "#reports")
            assert isinstance(app.screen, ReportScreen)
            screen = app.screen
            screen.query_one("#report-path", Input).value = str(
                tmp_path / "missing.json"
            )
            await click(pilot, "#open-report")
            assert "Cannot open report" in str(screen.content.content)
            screen.query_one("#report-path", Input).value = str(source)
            await pilot.pause(0.35)
            await click(pilot, "#open-report")
            assert "fixture-revision" in str(screen.content.content)
            assert "callback diagnostics" in str(screen.content.content).lower()

    asyncio.run(run())
