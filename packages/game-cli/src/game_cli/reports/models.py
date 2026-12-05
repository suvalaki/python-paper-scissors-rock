"""Report summaries preserve their measurement family and source."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class ReportFamily(StrEnum):
    PYPERF = "pyperf"
    CALLBACK_DIAGNOSTICS = "callback diagnostics"
    TRAINING_DIAGNOSTICS = "training diagnostics"


@dataclass(frozen=True, slots=True)
class ReportSection:
    title: str
    fields: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class ReportSummary:
    source: Path
    family: ReportFamily
    sections: tuple[ReportSection, ...]
