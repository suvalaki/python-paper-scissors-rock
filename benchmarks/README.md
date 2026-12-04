# Performance evidence

The reusable `game-benchmarks` workspace package supplies Pydantic Settings
commands for native pyperf benchmarks and separate callback, memory, and profile
diagnostics. Only this application depends on `pyperf>=2.11,<3`; the engine,
playable console application, and policy packages keep their existing dependency
boundaries. The [pyperf migration](https://github.com/suvalaki/python-tic-tac-toe/issues/23)
follows the [shared callback work](https://github.com/suvalaki/python-tic-tac-toe/pull/21)
in the review stack.

## Application and reusable suites

The concrete app owns console/startup profiles under
`apps/rock-paper-scissors/src/rock_paper_scissors/benchmarks/`.
`rock-paper-scissors-benchmark` and its compatible `matrix-benchmark` alias run all
four workloads below using shared registrations and native execution machinery.
`matrix-headless-benchmark` runs only the two reusable headless workloads;
`matrix-headless-diagnose` reports generic matrix telemetry/memory without app
operations. Shared machinery imports no concrete app. The app also owns
`matrix-diagnose` and `matrix-profile-play` compatibility commands.

## Collect and compare timing evidence

From the workspace root, record a baseline and a candidate with the same workload
and comparable machine conditions. Use a new output path for each run:

```console
uv run --locked matrix-benchmark --rounds 10000 --choices 3 --seed 42 --output benchmarks/reports/baseline.pyperf.json
uv run --locked matrix-benchmark --rounds 10000 --choices 3 --seed 42 --output benchmarks/reports/candidate.pyperf.json
uv run --locked python -m pyperf show benchmarks/reports/baseline.pyperf.json
uv run --locked python -m pyperf stats benchmarks/reports/baseline.pyperf.json
uv run --locked python -m pyperf check benchmarks/reports/baseline.pyperf.json
uv run --locked python -m pyperf compare_to benchmarks/reports/baseline.pyperf.json benchmarks/reports/candidate.pyperf.json --table
```

`matrix-benchmark` writes native pyperf JSON directly, to
`benchmarks/reports/pyperf.json` by default. The output can be consumed by pyperf
without conversion or a project-specific report reader. pyperf owns worker
management, loop calibration, warmups, measured values, statistics, stability
checks, and comparison output. No local repetition loop, median, or
instrumentation-ratio calculation wraps those results. Source and workload
metadata accompany the native results. `configured_rounds` and `headless_choices`
describe the supplied workload configuration; the console catalogue remains three
choices, and the startup case measures configuration/assembly without playing rounds.
The base Git revision and SHA-256 source
fingerprint distinguish uncommitted implementation changes. The fingerprint
covers workspace Python source/tests, project metadata, and the lockfile, with
line endings normalized; it excludes generated reports.

The public command uses Pydantic Settings and `CliApp`. Workload fields include
`--rounds`, `--choices`, `--seed`, `--sample-limit`, and `--history-window`.
Optional `--processes`, `--values`, `--loops`, `--warmups`, `--min-time`, and
`--timeout` map to pyperf's native options. Omit these controls for calibrated
performance runs unless the experiment calls for a deliberate configuration.
pyperf 2.11's timeout uses pipe polling that fails on Windows. The public command
rejects `--timeout` there as a configuration error; omit it on Windows. It does
not emulate or silently disable that option.
`--repeats` has been removed. Its replacement, `--processes`, controls the number
of pyperf worker runs; it does not reproduce the old count of in-process session
samples. Values and calibrated loops contribute further measurements within each
worker run.

The public settings adapter launches the app-owned `rock_paper_scissors.benchmarks.worker`
module with a compact, validated job JSON argument. That module registers the
workloads with pyperf's official `Runner`; pyperf's worker command interface is an
internal framework boundary, rather than a second public application CLI.

pyperf refuses an existing output file. A worker failure, timeout, or interrupted
run may leave a native file containing the benchmarks completed so far. Preserve
that native behavior: only a command that exits successfully establishes that the
whole suite completed. Inspect failures before reusing or deleting an output;
use a fresh name for the next complete run. Invalid public settings exit 2 and
benchmark failures exit 1.

## Workloads and timing boundaries

The suite registers these names:

| Benchmark | One timed operation |
|---|---|
| `headless_plain` | Fresh headless assembly, a complete configured session, and one bounded history-tail query |
| `headless_callbacks` | The same workload assembled with timing callbacks, including the same tail query and telemetry validation |
| `console_callbacks` | Fresh console configuration and assembly, all requested rounds with scripted `StringIO` input, callback validation, and discarded output |
| `startup` | A fresh interpreter running the application configuration and assembly probe through pyperf `bench_command` |

Both headless implementations use deterministic scripted participants, the actual
match runtime, fresh full-session `InMemoryHistory`, feedback counters, and
`NullRenderer`. They receive the same actions and workload. Fresh assembly and
the bounded tail query are inside the function benchmark, so the duration is for
that complete operation. The retained history intentionally grows with the
configured round count. `--history-window` bounds the retrieval, not the retained
session log.

The console workload uses the standard three-choice console game and the same
`GameApplication` path as interactive play. `--choices` selects the headless
catalogue size; it does not expand the playable console catalogue. Scripted
terminal input avoids human waiting, and output is discarded. It executes all
requested rounds. The startup benchmark launches
`python -m rock_paper_scissors.benchmarks.startup_probe`, which calls `GameApplication.configure`
and `GameApplication.build`. Its native command duration includes interpreter
and process startup; filesystem and import caches remain machine-dependent.

Running `uv run --locked python -m rock_paper_scissors.benchmarks.startup_probe` manually emits
one import/configuration/assembly phase snapshot. It is an optional diagnostic
probe, separate from pyperf's calibrated `startup` distribution.

Callback workloads reject incomplete sessions, game or callback diagnostics,
faulted timing sinks, and missing or unexpected required operation counts. An
optional observer failure can leave normal gameplay intact, but cannot count as
valid benchmark telemetry. The plain assembly remains the uninstrumented
comparison point. Profiling and allocation tracing do not run in these throughput
benchmarks.

Native timing distributions describe the registered operation. They are distinct
from the per-operation callback statistics below. Use the matching benchmark
names and workload metadata when comparing revisions, and inspect pyperf's
stability warnings before drawing conclusions. No numerical acceptance budgets
are set, and these results make no SLO claim.

## Diagnose callback cost and retained memory

`matrix-diagnose` is a separate diagnostic command. It shares the workload
settings and writes `benchmarks/reports/diagnostics.json` by default:

```console
uv run --locked matrix-diagnose --rounds 10000 --choices 3 --output benchmarks/reports/diagnostics.json
uv run --locked matrix-diagnose --rounds 10000 --choices 3 --output benchmarks/reports/diagnostics-with-profile.json --profile benchmarks/reports/headless.prof
uv run --locked python -m pstats benchmarks/reports/headless.prof
uv run --locked matrix-profile-play --rounds 3 --output benchmarks/reports/interactive.json
```

Diagnostic JSON contains source/workload metadata, callback operation statistics,
and history-memory points. It contains no repeated throughput samples or
benchmark comparison. The optional `--profile` path receives a standard cProfile
binary through `dump_stats`; inspect it with `pstats` or a compatible profile
viewer. There are no profile bundles, manifest/checksum references, or adjacent
text-profile mirrors. Keep both outputs when the diagnostic investigation needs
them; they are independent diagnostic artifacts. Diagnostic JSON replaces a
previous snapshot at its output path. The optional profile must use a distinct,
new path, so choose new names to retain both outputs from an investigation.

Callback statistics keep exact full-run counts, totals, minima, and maxima.
Nearest-rank median/p99 samples use a bounded recent window per operation
(`--sample-limit`, default 1,024), rather than an all-run percentile. Nested
operation timings are not additive. Wall and process CPU totals remain separate.
History tracing measures retained and peak Python allocations through
`tracemalloc`, not total process RSS or native allocations. It rejects an already
active trace without clearing or stopping the caller's trace.

`matrix-profile-play` retains its interactive callback diagnostics. It writes
operation statistics separately from terminal output; interactive session time
includes human waiting, identified by the human-wait operation. It does not
produce a pyperf benchmark or a cProfile binary.

## Correctness checks and historical evidence

Tests and smoke runs use tiny workloads, one process, one value, one loop, and no
warmups to verify registration, native JSON, validation, and command behavior
quickly. For example:

```console
uv run --locked matrix-benchmark --rounds 2 --choices 3 --processes 1 --values 1 --loops 1 --warmups 0 --output benchmarks/reports/smoke.pyperf.json
```

This is correctness evidence only. The forced loop count skips calibration and
the tiny sample is unsuitable for performance conclusions. Real measurements
should let pyperf calibrate and use enough worker runs and values for the
question. CI does not assert speed.

The [optimization decision](optimization.md) and retained
`reports/phase1-*.json` / `reports/phase1-*.profile.txt` files document the original
scalar baseline. Their `schema_version: 1` JSON is the historical custom report
format, with the source fingerprint recorded at that time. Those files predate
the policy-configuration ownership refactor, shared lifecycle callbacks, and
pyperf migration. They are neither current-source measurements nor native pyperf
results, and cannot be converted into equivalent pyperf worker evidence. Retain
their numbers and interpretation as history. Collect a new native baseline and
candidate for any current comparison.
