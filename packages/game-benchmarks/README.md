# game-benchmarks

Reusable matrix workloads, telemetry validation, source fingerprints, native
pyperf registration/execution and diagnostic reports. The headless suite has
`headless_plain` and `headless_callbacks`, with configurable catalogue size.

`register_headless` composes into app-owned workers. `BenchmarkSuite` supplies
the worker module to shared execution; `ConsoleProfile[ActionT]` supplies typed
configuration and input to shared console measurement. The library imports no
concrete application. Native pyperf controls calibration, workers and result files.

Run `matrix-headless-benchmark` / `matrix-headless-diagnose` for generic matrix
workloads. The rock-paper-scissors app owns its console/startup profiles and the
compatible four-workload `matrix-benchmark` command. See
[the benchmark guide](../../benchmarks/README.md).
