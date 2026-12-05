"""All report readers use the same bounded, strict JSON boundary."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import TypeIs

from policy_support.artifacts.files import read_json

MAX_REPORT_BYTES = 128 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class ReportDocument:
    source: Path
    data: dict[str, object]
    text: str


def _report_object(value: object) -> TypeIs[dict[str, object]]:
    return isinstance(value, dict) and all(isinstance(key, str) for key in value)


def read_document(path: Path) -> ReportDocument:
    data = read_json(path, MAX_REPORT_BYTES)
    if not _report_object(data):
        raise ValueError("expected a report JSON object")
    text = json.dumps(data, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    return ReportDocument(path, data, text)
