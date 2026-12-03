"""Diagnostic snapshots replace a prior snapshot only after serialization succeeds."""

from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import BaseModel


def write_snapshot(output: Path, report: BaseModel) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, ignore_cleanup_errors=True) as directory:
        staged = Path(directory) / "snapshot.json"
        staged.write_text(
            report.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        staged.replace(output)
