"""Text formatting is shared by terminal output and the report widget."""

from typing import override

from game_cli.reports.base import ReportView
from game_cli.reports.models import ReportSummary


class PlainReportView(ReportView[str]):
    @override
    def present(self, model: ReportSummary, /) -> str:
        sections = [f"{model.family.title()} report: {model.source}"]
        for section in model.sections:
            sections.append(section.title)
            sections.extend(f"  {name}: {value}" for name, value in section.fields)
        return "\n".join(sections) + "\n"
