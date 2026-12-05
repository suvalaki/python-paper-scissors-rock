"""Bounded UTF-8 JSON reads and atomic replacement, never pickle."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from game_engine.domain.validation import require_count
from policy_support.artifacts.json_data import unique_object
from policy_support.artifacts.nesting import require_bounded_nesting

MAX_FILE_BYTES = 128 * 1024 * 1024


def read_json(path: Path, max_bytes: int = MAX_FILE_BYTES) -> object:
    require_count(max_bytes, minimum=1, name="maximum artifact bytes")
    with path.open("rb") as stream:
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("artifact exceeds the file size limit")
    text = data.decode("utf-8")
    require_bounded_nesting(text)
    try:
        result: object = json.loads(text, object_pairs_hook=unique_object)
    except RecursionError as error:
        raise ValueError("artifact nesting exceeds the JSON decoder limit") from error
    return result


def write_json(
    path: Path, payload: dict[str, object], max_bytes: int = MAX_FILE_BYTES
) -> None:
    require_count(max_bytes, minimum=1, name="maximum artifact bytes")
    data = json.dumps(payload, allow_nan=False, sort_keys=True, separators=(",", ":"))
    if len(data.encode("utf-8")) + 1 > max_bytes:
        raise ValueError("artifact exceeds the file size limit")
    temporary: Path | None = None
    try:
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=path.name,
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(data + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        _remove_temporary(temporary)


def _remove_temporary(path: Path | None) -> None:
    if path is not None:
        path.unlink(missing_ok=True)
