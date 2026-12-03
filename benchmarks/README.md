# Performance evidence

The optional `game-benchmarks` workspace application supplies typed drivers and
Pydantic Settings commands. Packaging it separately keeps imports/test discovery
reproducible and adds no dependency to the engine or playable application.

From the workspace root:

```console
uv run --locked matrix-benchmark --rounds 10000 --choices 3 --repeats 5 --output benchmarks/reports/phase1-three-choices.json
uv run --locked matrix-benchmark --rounds 10000 --choices 9 --repeats 5 --output benchmarks/reports/phase1-nine-choices.json
uv run --locked matrix-profile-play --rounds 3 --output benchmarks/reports/interactive.json
```

Each suite report records the workload, Python/package/platform metadata, base Git
revision, and a SHA-256 fingerprint of workspace Python sources/tests, project
metadata, and lockfile. The fingerprint includes uncommitted implementation files
and excludes reports. Line endings are normalized. Its versioned profile artifact
captures the plain scalar workload with cProfile/pstats; profiling and allocation
tracing are excluded from throughput measurements.

The JSON manifest references an immutable profile under `<report>.profiles/`,
with a relative path and SHA-256 checksum. Publication replaces the manifest only
after the profile is complete, so it is the authoritative artifact reference.
The adjacent `.profile.txt` is a compatibility mirror; concurrent publication or
process interruption can leave that mirror out of sync. Readers requiring a
consistent pair must follow the manifest. Old immutable versions are retained.
Reports written before this scheme have no `profile_artifact` field.

The headless comparison uses deterministic scripted participants, the actual match
runtime, fresh full-session in-memory history, feedback counters, and no-output
rendering. Plain and timed assemblies get the same actions and workload; a warmup
per assembly is excluded. Bounded tail queries run after each timed session and
are excluded from session throughput. History retention is intentional and measured
separately at zero, up to 1,000, and the configured round count.

The application workload uses the same console assembly with scripted input and
discarded output, separating policy decisions from human-input boundaries and
formatting from output. `matrix-profile-play` measures real waiting through those
same lifecycle callbacks and writes timings separately from terminal output. Session wall
time in interactive reports includes waiting; human-wait samples identify it.

Full-run counts, totals, minima, and maxima are exact. Nearest-rank median/p99 operation samples
use a bounded recent window per operation (default 1,024), not an unbounded event
log or an all-run percentile. Nested operation timings are not additive. Report
wall and process CPU times separately. Fresh-interpreter startup samples include
import/configuration/assembly breakdowns; filesystem caches are uncontrolled.
tracemalloc measures Python allocations, not total native process memory.

The timing observer uses the engine's callback middleware and the application's
extended stages. Clock or sink failures leave gameplay results intact, but cause
benchmark runs to fail rather than publish incomplete measurements. Child-process
timeouts, failures, and malformed metadata have operational diagnostics and exit
status 1; invalid settings exit 2. The memory probe rejects an already active
tracemalloc session without clearing or stopping the caller's trace.

Fresh-interpreter startup, retained-memory tracing, and cProfile are external
probes. Memory and profile probes validate workload completion separately;
startup measures imports before application callbacks can exist, then configures
and builds through `GameApplication`. Per-operation gameplay timing uses the shared
callback interface.

No acceptance budgets are set for this baseline. Timing numbers are evidence for
the optimization decision, not correctness-test thresholds or claims about other
hardware. Standard quality checks exercise tiny workloads, result equivalence,
aggregation, bounded retention, and serialization; CI does not assert speed.

The [optimization decision](optimization.md) records the evidence and rationale
for retaining the scalar baseline at the end of Phase 1.

The retained Phase 1 reports predate the policy-configuration ownership refactor
and the shared lifecycle callback implementation.
Their recorded fingerprints identify that historical source. New benchmark runs
produce a current fingerprint and should use a new output name when retaining
comparison evidence.
