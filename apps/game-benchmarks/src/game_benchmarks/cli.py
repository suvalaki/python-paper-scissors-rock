"""The benchmark command writes explicitly versioned evidence without timing assertions."""

import sys
from pathlib import Path

from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError

from game_benchmarks.settings import BenchmarkSettings
from game_benchmarks.suite import profile_workload, run_suite


def main(args: list[str] | None = None) -> int:
    try:
        settings = CliApp.run(BenchmarkSettings, cli_args=args, cli_exit_on_error=False)
        report = run_suite(settings, Path.cwd())
        settings.output.parent.mkdir(parents=True, exist_ok=True)
        settings.output.write_text(
            report.model_dump_json(indent=2) + "\n", encoding="utf-8"
        )
        settings.output.with_suffix(".profile.txt").write_text(
            profile_workload(settings), encoding="utf-8"
        )
    except (SettingsError, ValidationError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    except (OSError, RuntimeError) as exc:
        print(f"Benchmark error: {exc}", file=sys.stderr)
        return 1
    print(
        f"Wrote {settings.output}; instrumentation wall-time ratio {report.instrumentation_wall_ratio:.3f}x"
    )
    return 0
