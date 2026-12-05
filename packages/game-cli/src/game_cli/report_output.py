"""Select a human-readable or JSON representation of a typed CLI report."""

from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, Field

type ReportFormat = Literal["text", "json"]


class ReportOutputArguments(BaseModel):
    format: ReportFormat = Field(
        default="text", description="Terminal output: text or one JSON report."
    )


def json_output(report: BaseModel) -> str:
    return report.model_dump_json(indent=2) + "\n"


def output_adapter[T: BaseModel](
    format: ReportFormat, text: Callable[[T], str]
) -> Callable[[T], str]:
    return json_output if format == "json" else text
