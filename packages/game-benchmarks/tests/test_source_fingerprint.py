"""Packaged manifests participate in source identity, independently of line endings."""

from pathlib import Path

from game_benchmarks.reporting import source_fingerprint


def test_packaged_policy_manifest_changes_source_identity(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname='example'\n")
    (tmp_path / "uv.lock").write_text("version = 1\n")
    resource = tmp_path / "apps/example/src/example/policies.toml"
    resource.parent.mkdir(parents=True)
    resource.write_bytes(b"schema_version = 1\n")
    baseline = source_fingerprint(tmp_path)
    resource.write_bytes(b"schema_version = 1\r\n")
    assert source_fingerprint(tmp_path) == baseline
    resource.write_bytes(b"schema_version = 2\n")
    assert source_fingerprint(tmp_path) != baseline
