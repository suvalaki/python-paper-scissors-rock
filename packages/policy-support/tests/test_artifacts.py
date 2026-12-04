"""Portable table validation stays independent of tensor libraries."""

import json
from pathlib import Path

import pytest

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification
from policy_support.artifacts.files import read_json, write_json
from policy_support.artifacts.json_data import mapping
from policy_support.artifacts.models import InferenceArtifact, LearnerVersions
from policy_support.artifacts.nesting import MAX_JSON_DEPTH, require_bounded_nesting
from policy_support.artifacts.tables import (
    TABLE_FIELDS,
    decode_table,
    encode_table,
    load_table,
    save_table,
)
from policy_support.artifacts.text import TextActions
from policy_support.tabular.data import TableData
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.options import TablePolicyOptions
from policy_support.tabular.parameters import Algorithm, LearningParameters
from policy_support.tabular.space import HistorySpace

SPEC = MatrixSpecification(ChoiceCatalogue(("a", "b")), ((0, 2), (-2, 0)))
CODEC = TextActions[str]()


def artifact() -> InferenceArtifact[str]:
    options = TablePolicyOptions(history=0)
    space = options.space(SPEC.catalogue)
    metadata = TableMetadata(SPEC, PlayerId.FIRST, space.shape, options.objective)
    return InferenceArtifact(
        TableData(metadata, ((1.5, 2.5), (0, 0)), ((1, 1), (0, 0))),
        Algorithm.SARSA,
        LearningParameters(),
        LearnerVersions("1", "2", "3", "4"),
    )


def test_file_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "table.json"
    save_table(path, artifact(), CODEC)
    assert load_table(path, SPEC, PlayerId.FIRST, CODEC) == artifact()
    with pytest.raises(ValueError, match="incompatible"):
        load_table(path, SPEC, PlayerId.SECOND, CODEC)
    write_json(path, {"replacement": 1})
    assert read_json(path) == {"replacement": 1}
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize(
    "field,value",
    [
        ("format", "future"),
        ("algorithm", "other"),
        ("values", [[float("nan"), 0], [0, 0]]),
        ("values", [[1e100, 0], [0, 0]]),
        ("visits", [[True, 0], [0, 0]]),
        ("visits", [[2**63, 0], [0, 0]]),
        ("visits", [[0, 0], [1, 0]]),
    ],
)
def test_invalid_payloads(field: str, value: object) -> None:
    raw: object = json.loads(json.dumps(encode_table(artifact(), CODEC)))
    data = mapping(raw, TABLE_FIELDS)
    data[field] = value
    with pytest.raises(ValueError):
        decode_table(data, SPEC, PlayerId.FIRST, CODEC)


@pytest.mark.parametrize(
    "field,value",
    [
        ("history", 10000000),
        ("precision", "float16"),
        ("rows", True),
        ("encoder", "new"),
        ("actions", ["b", "a"]),
        ("rewards", [[0, 3], [-3, 0]]),
        ("tolerance", True),
        ("discount", 1),
    ],
)
def test_incompatible_metadata(field: str, value: object) -> None:
    payload = encode_table(artifact(), CODEC)
    metadata = payload["metadata"]
    assert isinstance(metadata, dict)
    metadata[field] = value
    raw: object = json.loads(json.dumps(payload))
    with pytest.raises(ValueError):
        decode_table(raw, SPEC, PlayerId.FIRST, CODEC)


def test_bounded_duplicate_and_malformed_reads(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    for data in (b'{"a":1,"a":2}', b"\xff", b"{"):
        path.write_bytes(data)
        with pytest.raises((ValueError, UnicodeError)):
            read_json(path)
    path.write_bytes(b'"too long"')
    with pytest.raises(ValueError, match="size"):
        read_json(path, 3)


def test_no_terminal_row_round_trip_and_nested_input(tmp_path: Path) -> None:
    initial = artifact()
    shape = HistorySpace(2, 0, TableLimits(10, 20, 200)).shape
    metadata = TableMetadata(
        SPEC, PlayerId.FIRST, shape, initial.table.metadata.objective
    )
    unreserved = InferenceArtifact(
        TableData(metadata, ((1, 2),), ((3, 4),)),
        initial.algorithm,
        initial.parameters,
        initial.versions,
    )
    path = tmp_path / "unreserved.json"
    save_table(path, unreserved, CODEC)
    assert load_table(path, SPEC, PlayerId.FIRST, CODEC) == unreserved
    path.write_text("[" * 5000 + "0" + "]" * 5000)
    with pytest.raises(ValueError, match="nesting"):
        read_json(path)


def test_failed_serialization_preserves_previous_file(tmp_path: Path) -> None:
    path = tmp_path / "existing.json"
    write_json(path, {"valid": 1})
    original = path.read_bytes()
    with pytest.raises(ValueError):
        write_json(path, {"invalid": float("inf")})
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]
    with pytest.raises(ValueError, match="size"):
        write_json(path, {"large": "x" * 100}, max_bytes=16)
    assert path.read_bytes() == original


def test_writer_reader_exact_byte_budget_matches_on_every_platform(
    tmp_path: Path,
) -> None:
    path = tmp_path / "exact.json"
    write_json(path, {"ok": 1}, max_bytes=9)
    assert path.read_bytes() == b'{"ok":1}\n'
    assert read_json(path, max_bytes=9) == {"ok": 1}
    with pytest.raises(ValueError, match="size"):
        write_json(path, {"ok": 1}, max_bytes=8)
    assert path.read_bytes() == b'{"ok":1}\n'


def test_explicit_nesting_limit_ignores_escaped_string_contents(tmp_path: Path) -> None:
    path = tmp_path / "depth.json"
    path.write_text("[" * MAX_JSON_DEPTH + "0" + "]" * MAX_JSON_DEPTH)
    assert isinstance(read_json(path), list)
    path.write_text("[" * (MAX_JSON_DEPTH + 1) + "0" + "]" * (MAX_JSON_DEPTH + 1))
    with pytest.raises(ValueError, match="nesting"):
        read_json(path)
    text = '[{\\"' * 1000
    path.write_text(json.dumps({"text": text}))
    assert read_json(path) == {"text": text}
    require_bounded_nesting(json.dumps({"escaped": '\\\\\\"\\u005b'}))
