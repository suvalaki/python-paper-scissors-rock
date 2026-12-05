"""Round-trip TOML edits preserve unrelated tables and use atomic replacement."""

import os
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

import tomlkit
from tomlkit.items import AoT, Table

from rock_paper_scissors.library.manifest import (
    MAX_MANIFEST_BYTES,
    parse_manifest,
    read_text,
    relative_entry,
)
from rock_paper_scissors.library.schemas import RpsPolicyEntry


def fingerprint(path: Path) -> str | None:
    return (
        sha256(read_text(path).encode("utf-8")).hexdigest() if path.exists() else None
    )


def _table(entry: RpsPolicyEntry, directory: Path) -> Table:
    entry = relative_entry(entry, directory)
    result = tomlkit.table()
    result.add("id", entry.id)
    result.add("label", entry.label)
    if entry.description:
        result.add("description", entry.description)
    result.add(
        "configuration", entry.configuration.model_dump(mode="json", exclude_none=True)
    )
    return result


def render_import(target: Path, entries: tuple[RpsPolicyEntry, ...]) -> str:
    content = read_text(target) if target.exists() else "schema_version = 1\n"
    manifest = parse_manifest(content, str(target))
    document = tomlkit.parse(content)
    existing = document.get("policies")
    policies = existing if isinstance(existing, AoT) else tomlkit.aot()
    if not isinstance(existing, AoT):
        for entry in manifest.policies:
            policies.append(_table(entry, target.parent))
    positions = {entry.id: index for index, entry in enumerate(manifest.policies)}
    for entry in entries:
        if entry.id in positions:
            policies[positions[entry.id]] = _table(entry, target.parent)
        else:
            positions[entry.id] = len(policies)
            policies.append(_table(entry, target.parent))
    document["policies"] = policies
    result = tomlkit.dumps(document)
    parse_manifest(result, str(target))
    return result


def atomic_write(path: Path, content: str, expected_digest: str | None) -> None:
    data = content.encode("utf-8")
    if len(data) > MAX_MANIFEST_BYTES:
        raise ValueError("import would exceed the manifest size limit")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with NamedTemporaryFile(
            mode="wb", dir=path.parent, prefix=path.name, delete=False
        ) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if fingerprint(path) != expected_digest:
            raise ValueError("target manifest changed; validate the import again")
        os.replace(temporary, path)
    finally:
        _remove_temporary(temporary)


def _remove_temporary(path: Path | None) -> None:
    if path is not None:
        path.unlink(missing_ok=True)
