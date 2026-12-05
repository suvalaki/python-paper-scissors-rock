"""Framework-free portable tables exercise library inspection and registration."""

from collections.abc import Callable
from pathlib import Path

import pytest
import tomlkit

from game_engine.domain.identities import PlayerId
from policy_support.artifacts.models import InferenceArtifact, LearnerVersions
from policy_support.artifacts.tables import save_table
from policy_support.artifacts.text import TextActions
from policy_support.tabular.data import TableData
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.options import TablePolicyOptions
from policy_support.tabular.parameters import Algorithm, LearningParameters
from rock_paper_scissors.library.schemas import RpsPolicyEntry, RpsPolicyManifest
from rps_game_definition.game import STANDARD_GAME, Gesture


@pytest.fixture
def make_table(tmp_path: Path) -> Callable[[Algorithm, PlayerId], Path]:
    def create(algorithm: Algorithm, player: PlayerId) -> Path:
        options = TablePolicyOptions(history=1)
        shape = options.space(STANDARD_GAME.catalogue).shape
        metadata = TableMetadata(STANDARD_GAME, player, shape, options.objective)
        values = (
            (0.0, 2.0, 0.0),
            *((0.0, 0.0, 0.0) for _ in range(shape.state_count - 1)),
        )
        artifact = InferenceArtifact(
            TableData(
                metadata, values, tuple((0, 0, 0) for _ in range(shape.state_count))
            ),
            algorithm,
            LearningParameters(),
            LearnerVersions("1", "1", "1", "1"),
        )
        path = tmp_path / f"{algorithm.value}-{player.name}.json"
        save_table(path, artifact, TextActions[Gesture]())
        return path

    return create


@pytest.fixture
def make_manifest() -> Callable[[Path, tuple[RpsPolicyEntry, ...]], Path]:
    def create(path: Path, entries: tuple[RpsPolicyEntry, ...]) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        manifest = RpsPolicyManifest(schema_version=1, policies=entries)
        path.write_text(
            tomlkit.dumps(manifest.model_dump(mode="json", exclude_none=True)),
            encoding="utf-8",
        )
        return path

    return create
