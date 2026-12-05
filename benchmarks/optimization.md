# Scalar baseline decision

Retain the standard-library scalar implementation. No numerical acceptance
budget has been set, so these measurements establish a reference and do not claim
to meet an SLO. There is no demonstrated budget miss to justify an implementation
or dependency change during this milestone.

This is the historical Phase 1 decision. The reports use the former custom
`schema_version: 1` format and the fingerprint recorded below. They predate the
shared callbacks and [pyperf migration](https://github.com/suvalaki/python-tic-tac-toe/issues/23).
Their numbers are preserved as evidence for that revision; they are not native
pyperf data, cannot be converted into equivalent pyperf worker evidence, and make
no current-source performance claim. Use the [current benchmark procedure](README.md)
to collect a fresh native baseline before comparing a candidate.

The evidence is the [three-choice report](https://github.com/suvalaki/python-tic-tac-toe/blob/495f2fda9ae62d34368f72148bab11617bf463e0/benchmarks/reports/phase1-three-choices.json),
[nine-choice report](https://github.com/suvalaki/python-tic-tac-toe/blob/495f2fda9ae62d34368f72148bab11617bf463e0/benchmarks/reports/phase1-nine-choices.json), and their paired
[three-choice profile](https://github.com/suvalaki/python-tic-tac-toe/blob/495f2fda9ae62d34368f72148bab11617bf463e0/benchmarks/reports/phase1-three-choices.profile.txt) and
[nine-choice profile](https://github.com/suvalaki/python-tic-tac-toe/blob/495f2fda9ae62d34368f72148bab11617bf463e0/benchmarks/reports/phase1-nine-choices.profile.txt). Both workloads run
10,000 rounds, five measured repetitions, fresh full-session history, deterministic
participants, and no-output rendering. Workload configuration, versions, platform,
and limitations are retained in the reports.

| Measurement | Three choices | Nine choices |
|---|---:|---:|
| Median direct session wall time | 260.87 ms | 300.78 ms |
| Median direct session CPU time | 250.00 ms | 296.88 ms |
| Direct throughput | 38,333 rounds/s | 33,247 rounds/s |
| Median measured session wall time | 507.95 ms | 544.57 ms |
| Measured/direct wall-time ratio | 1.947x | 1.811x |
| Recent-window transition p99 | 76.4 us | 106.1 us |
| Median fresh-interpreter startup | 442.46 ms | 474.03 ms |
| Retained Python allocations after 10,000 rounds | 11,041,469 bytes | 11,044,540 bytes |

Quantiles above describe the bounded recent operation window, not a full-run p99.
Session medians use all five samples. CPU/wall clocks have different resolution,
and scheduling/filesystem caches are uncontrolled. Traced memory is Python
allocation retention rather than native process RSS. After subtracting the empty
assembly, retention is approximately 1.1 kB per completed round, consistent with
the full-session log and approximately linear between 1,000 and 10,000 rounds.

The scalar profiles concentrate work in environment transitions and typed record
construction. Potential future experiments include reusing immutable observations
at completed-state boundaries and reducing redundant temporary allocations. Such
changes need a relevant workload target, differential tests, and comparable
before/after evidence. Matrix lookup itself has no established numerical-batch
bottleneck. An optional numerical backend would introduce conversion, startup,
distribution, and maintenance costs that these scalar workloads do not justify.

Instrumentation has a visible cost and is an optional component assembly. Normal
play uses the direct assembly. Full-run aggregates and bounded sample windows
provide attribution without accumulating an unbounded measurement log.

At that decision, no production Python source, dependency, or workload changed.
The source fingerprint was
`495d90ac610eae7eff0bf141417045ac8b89ab5a0ef281e5c092fdb105235615`.
Consequently, there is no distinct optimized implementation requiring an additional
performance comparison. The existing direct/measured record and transcript tests,
full quality gate, retained reports, and unchanged fingerprint are the validation
evidence for that revision. A subsequent ownership refactor moved policy settings
and builders into policy packages and introduced a single opponent setting on the
play command. These retained reports are historical evidence for their recorded
fingerprint; rerun the workload before making current-source performance claims.
Revisit this decision when a concrete latency, throughput, retention,
startup, or inference workload supplies an unmet target.
