"""Manifest resolution is ordered, typed and independent of live policy state."""

import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from fixed_policy.settings import FixedPolicySettings
from game_cli.library.models import Invalid, Ready, Unavailable
from game_engine.domain.identities import PlayerId
from policy_support.tabular.parameters import Algorithm
from policy_support.tabular.precision import ValuePrecision
from rock_paper_scissors.library.repository import RpsPolicyLibrary
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rps_game_definition.game import Gesture
from rps_sarsa_policy.frozen_settings import RpsFrozenSarsaPolicySettings


def test_packaged_defaults_are_complete_and_fresh() -> None:
    library = RpsPolicyLibrary()
    assert len(library.entries) == 18
    assert {
        "fixed-rock",
        "fixed-paper",
        "fixed-scissors",
        "random",
        "sarsa-standard",
        "q-learning-standard",
        "ppo-pretrained",
        "dqn-pretrained",
    } <= {entry.id for entry in library.entries}
    first = library.prepare("mirror-last", PlayerId.SECOND, 2)
    second = library.prepare("mirror-last", PlayerId.SECOND, 2)
    assert first.policy is not second.policy
    assert first.feedback == (first.policy,)
    assert second.feedback == (second.policy,)
    assert isinstance(library.describe("random").availability, Ready)


def test_complete_entry_replacement_preserves_order_and_repeated_sources(
    tmp_path: Path, make_manifest: Callable[[Path, tuple[RpsPolicyEntry, ...]], Path]
) -> None:
    a = make_manifest(
        tmp_path / "a.toml",
        (
            RpsPolicyEntry(
                id="fixed-rock",
                label="A",
                configuration=FixedPolicySettings[Gesture](choice=Gesture.PAPER),
            ),
        ),
    )
    b = make_manifest(
        tmp_path / "b.toml",
        (
            RpsPolicyEntry(
                id="fixed-rock",
                label="B",
                configuration=FixedPolicySettings[Gesture](choice=Gesture.SCISSORS),
            ),
        ),
    )
    library = RpsPolicyLibrary((a, b, a))
    assert library.files == (a, b, a)
    assert library.entries[0].id == "fixed-rock"
    assert library.entry("fixed-rock").label == "A"
    assert library.entry("fixed-rock").origin.path == a
    assert library.settings("fixed-rock").kind == "fixed"
    assert library.reload().entries[0].label == "A"
    with pytest.raises(ValueError, match="unknown policy ID"):
        library.entry("missing")


@pytest.mark.parametrize(
    "content",
    [
        "",
        "schema_version=2\n",
        "schema_version=true\n",
        "schema_version=1\nunknown=3\n",
        'schema_version=1\n[[policies]]\nid=" "\nlabel="X"\n[policies.configuration]\nkind="random"\n',
        'schema_version=1\n[[policies]]\nid="x"\nlabel=" "\n[policies.configuration]\nkind="random"\n',
        'schema_version=1\n[[policies]]\nid="x"\nlabel="X"\n[policies.configuration]\nkind="unknown"\n',
        'schema_version=1\n[[policies]]\nid="x"\nlabel="X"\n[policies.configuration]\nkind="random"\n[[policies]]\nid="x"\nlabel="Y"\n[policies.configuration]\nkind="random"\n',
        'schema_version=1\n[[policies]]\nid="huge"\nlabel="Huge"\n[policies.configuration]\nkind="sarsa"\nhistory=1000000\n',
    ],
)
def test_invalid_manifests_fail_before_a_policy_is_created(
    tmp_path: Path, content: str
) -> None:
    path = tmp_path / "invalid.toml"
    path.write_text(content)
    with pytest.raises(ValueError):
        RpsPolicyLibrary((path,))


def test_relative_artifact_inspection_uses_declared_enums_and_seat(
    tmp_path: Path,
    make_table: Callable[[Algorithm, PlayerId], Path],
    make_manifest: Callable[[Path, tuple[RpsPolicyEntry, ...]], Path],
) -> None:
    table = make_table(Algorithm.SARSA, PlayerId.SECOND)
    manifest = make_manifest(
        tmp_path / "library.toml",
        (
            RpsPolicyEntry(
                id="trained",
                label="Trained",
                configuration=RpsFrozenSarsaPolicySettings(path=Path(table.name)),
            ),
        ),
    )
    library = RpsPolicyLibrary((manifest,))
    details = library.describe("trained")
    assert details.positions == (PlayerId.SECOND,)
    assert details.artifact is not None
    assert details.artifact.history == 1
    assert details.artifact.algorithm is Algorithm.SARSA
    assert details.artifact.precision is ValuePrecision.FLOAT32
    assert library.settings("trained").kind == "frozen-sarsa"
    assert library.prepare("trained", PlayerId.SECOND).feedback
    with pytest.raises(ValueError, match="first seat"):
        library.prepare("trained", PlayerId.FIRST)
    with pytest.raises(ValueError, match="first seat"):
        library.select_random(("trained",), PlayerId.FIRST, 3)
    raw = json.loads(table.read_text())
    raw["metadata"]["rewards"][0][1] = 9
    raw["metadata"]["rewards"][1][0] = -9
    table.write_text(json.dumps(raw))
    assert isinstance(library.describe("trained").availability, Invalid)
    with pytest.raises(ValueError, match="incompatible"):
        library.prepare("trained", PlayerId.SECOND)


def test_random_selection_is_seeded_and_preflighted() -> None:
    library = RpsPolicyLibrary()
    pool = ("fixed-rock", "fixed-paper", "fixed-scissors")
    assert (
        library.select_random(pool, PlayerId.SECOND, 17).id
        == library.select_random(pool, PlayerId.SECOND, 17).id
    )
    with pytest.raises(ValueError, match="unique IDs"):
        library.select_random(("random", "random"))
    with pytest.raises(ValueError, match="unknown policy"):
        library.select_random(("missing",))


def test_missing_artifact_stays_visible_but_unavailable(
    tmp_path: Path, make_manifest: Callable[[Path, tuple[RpsPolicyEntry, ...]], Path]
) -> None:
    manifest = make_manifest(
        tmp_path / "library.toml",
        (
            RpsPolicyEntry(
                id="missing",
                label="Missing table",
                configuration=RpsFrozenSarsaPolicySettings(path=Path("missing.json")),
            ),
        ),
    )
    library = RpsPolicyLibrary((manifest,))
    assert isinstance(library.entry("missing").availability, Unavailable)
    assert isinstance(library.describe("missing").availability, Unavailable)
    with pytest.raises(ValueError, match="does not exist"):
        library.select_random(("missing",))


def test_startup_does_not_import_learning_or_training_modules() -> None:
    code = "from rock_paper_scissors.library import RpsPolicyLibrary; import sys; library=RpsPolicyLibrary(); assert len(library.entries)==18; assert not {'torch','skrl','policy_training'} & sys.modules.keys()"
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
