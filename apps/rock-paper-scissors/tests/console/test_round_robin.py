"""Tournament results include both seats, isolated repeats and user TOML recipes."""

import json
from pathlib import Path

import pytest

from rock_paper_scissors.cli import main


def test_tournament_uses_manifest_and_reverses_seats(tmp_path: Path) -> None:
    manifest = tmp_path / "team.toml"
    manifest.write_text(
        'schema_version = 1\n[[policies]]\nid = "team-paper"\nlabel = "Paper"\n'
        '[policies.configuration]\nkind = "fixed"\nchoice = "paper"\n'
    )
    output = tmp_path / "report.json"
    args = [
        "--policy-manifest",
        str(manifest),
        "round-robin",
        "--policies",
        "fixed-rock,team-paper",
        "--rounds",
        "3",
        "--repeats",
        "2",
        "--output",
        str(output),
    ]
    assert main(args) == 0
    fixtures = json.loads(output.read_text())["fixtures"]
    assert len(fixtures) == 4
    assert [match["seed"] for match in fixtures] == [42, 43, 42, 43]
    for match in fixtures:
        assert match["draws"] == 0
        assert match["first_wins"] == (3 if match["first"] == "team-paper" else 0)
        assert match["second_wins"] == (3 if match["second"] == "team-paper" else 0)


def test_tournament_requires_distinct_ids() -> None:
    assert main(["round-robin", "--policies", "fixed-rock,fixed-rock"]) == 2


def test_json_stdout_matches_file_and_includes_matrix(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "tournament.json"
    assert (
        main(
            [
                "round-robin",
                "--policies",
                "fixed-rock,fixed-paper,mirror-last",
                "--rounds",
                "3",
                "--output",
                str(path),
                "--format",
                "json",
            ]
        )
        == 0
    )
    stdout = capsys.readouterr().out
    assert stdout == path.read_text()
    data = json.loads(stdout)
    rates = data["win_percentages"]
    assert rates["fixed-rock"]["fixed-paper"] == 0
    assert rates["fixed-paper"]["fixed-rock"] == 100
    assert rates["mirror-last"]["mirror-last"] is None
    assert rates["mirror-last"]["fixed-paper"] == 0
    assert rates["fixed-paper"]["mirror-last"] == pytest.approx(100 / 3)
    assert data["standings"][0]["policy"] == "fixed-paper"


def test_watch_json_emits_one_document(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        main(
            [
                "watch",
                "--first",
                "fixed-rock",
                "--second",
                "fixed-paper",
                "--rounds",
                "3",
                "--pace",
                "0",
                "--format",
                "json",
            ]
        )
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data["completed_rounds"] == 3
    assert data["match"]["participants"]["second"]["id"] == "fixed-paper"
    assert data["statistics"]["second"]["wins"] == 3
