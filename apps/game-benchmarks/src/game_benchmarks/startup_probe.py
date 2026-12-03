"""A fresh interpreter reports import/configuration/assembly phase durations."""

import io
import json
from time import perf_counter_ns, process_time_ns


def main() -> None:
    cpu_start, start = process_time_ns(), perf_counter_ns()
    from pydantic_settings import CliApp

    from game_cli.assembly import build_game
    from game_cli.opponents.fixed import FixedOpponentSettings
    from game_cli.settings import GameSettings

    imports_end = perf_counter_ns()
    settings = CliApp.run(
        GameSettings, cli_args=["play", "--rounds", "1", "fixed", "--choice", "rock"]
    )
    configuration_end = perf_counter_ns()
    if settings.play is None or not isinstance(
        settings.play.fixed, FixedOpponentSettings
    ):
        raise RuntimeError("startup probe configuration did not select fixed play")
    build_game(settings.play, settings.play.fixed, io.StringIO("q\n"), io.StringIO())
    assembly_end = perf_counter_ns()
    print(
        json.dumps(
            {
                "imports_wall_ns": imports_end - start,
                "configuration_wall_ns": configuration_end - imports_end,
                "assembly_wall_ns": assembly_end - configuration_end,
                "total_cpu_ns": process_time_ns() - cpu_start,
            }
        )
    )


if __name__ == "__main__":
    main()
