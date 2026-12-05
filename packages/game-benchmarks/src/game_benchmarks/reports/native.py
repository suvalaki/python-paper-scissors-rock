"""Native pyperf owns decoding and timing statistics."""

from pathlib import Path
from typing import override

from pyperf import BenchmarkSuite

from game_benchmarks.reports.input import read_document
from game_cli.reports.base import ReportReader
from game_cli.reports.models import ReportFamily, ReportSection, ReportSummary


class NativePyperfReader(ReportReader):
    @override
    def read(self, path: Path, /) -> ReportSummary:
        document = read_document(path)
        try:
            suite = BenchmarkSuite.loads(document.text)
            return self._summary(path, suite)
        except (
            AttributeError,
            ArithmeticError,
            KeyError,
            TypeError,
            RecursionError,
        ) as error:
            raise ValueError(f"malformed native pyperf report: {error}") from error

    def _summary(self, path: Path, suite: BenchmarkSuite) -> ReportSummary:
        sections: list[ReportSection] = []
        for name in suite.get_benchmark_names():
            benchmark = suite.get_benchmark(name)
            values = benchmark.get_values()
            fields = [
                ("samples", str(len(values))),
                ("unit", benchmark.get_unit()),
            ]
            if values:
                fields.extend(
                    (
                        ("mean", f"{benchmark.mean():.6g}"),
                        ("median", f"{benchmark.median():.6g}"),
                    )
                )
            else:
                fields.append(
                    ("measurement", "No measured values; warmup/calibration data only")
                )
            if len(values) > 1:
                fields.append(("standard deviation", f"{benchmark.stdev():.6g}"))
            fields.extend(
                (key, str(value))
                for key, value in sorted(benchmark.get_metadata().items())
            )
            sections.append(ReportSection(name, tuple(fields)))
        return ReportSummary(path, ReportFamily.PYPERF, tuple(sections))
