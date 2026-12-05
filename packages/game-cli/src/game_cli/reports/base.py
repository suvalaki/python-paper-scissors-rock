"""Report loading and presentation are independently replaceable."""

from abc import abstractmethod
from pathlib import Path
from typing import Protocol

from game_cli.reports.models import ReportSummary
from game_cli.views.base import View


class ReportReader(Protocol):
    @abstractmethod
    def read(self, path: Path, /) -> ReportSummary: ...


class ReportView[ResultT](View[ReportSummary, ResultT], Protocol):
    pass
