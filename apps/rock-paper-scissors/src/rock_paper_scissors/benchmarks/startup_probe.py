"""A fresh interpreter reports import/configuration/assembly phase durations."""

import io
import json
from time import perf_counter_ns, process_time_ns


def main() -> None:
    cpu_start, start = process_time_ns(), perf_counter_ns()
    from rock_paper_scissors.application import GameApplication

    imports_end = perf_counter_ns()
    application = GameApplication()
    command = application.configure(
        ["play", "--rounds", "1", "fixed", "--choice", "rock"]
    )
    configuration_end = perf_counter_ns()
    application.build(command, io.StringIO("q\n"), io.StringIO())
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
