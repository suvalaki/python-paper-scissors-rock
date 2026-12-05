"""The report widget specializes the shared typed text report formatter."""

from game_cli.reports.models import ReportSummary
from game_cli.reports.plain import PlainReportView
from game_cli.tui.text_view import TextualView


class TuiReportView(TextualView[ReportSummary]):
    def __init__(self) -> None:
        super().__init__(PlainReportView(), "Benchmark report", "report-content")
