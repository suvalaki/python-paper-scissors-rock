# Benchmark results

These runs use the Windows working tree based on `4dca3e6`. The pyperf files and game diagnostics record the source fingerprint, including uncommitted Python changes. Use the tournament report to compare opponents and the pyperf reports to measure execution time.

| Report | Workload |
|---|---|
| [Built-in policy standings](default-round-robin.md) and [match results](default-round-robin.json) | All 16 default policies, both seats, 100 rounds per match, seed 42. |
| [Round robin](round-robin.json) | Fixed rock, mirror last and counter last. Both seat orders, 1,000 rounds per match, seeds 42–44. Each row records one match. |
| [Three choices](game-3.pyperf.json) and [nine choices](game-9.pyperf.json) | 10,000-round headless runs, a concrete three-choice console workload, and fresh-process startup. The choice count applies to the headless runs. |
| [Game diagnostics](game-diagnostics.json) | Three-choice runtime callbacks and allocation measurements. |
| [Training timings](training.pyperf.json) and [training diagnostics](training-diagnostics.json) | Tabular training with and without callbacks, CLI startup, and a separate five-segment diagnostic run. |
| [Held-out evaluation](tabular-evaluation.json) | SARSA and Q-learning evaluated across 24 configurations and 1,728 held-out sessions. Includes three separate self-play experiments. |

The timing suites used two workers, one warmup and three measured values per worker, with one loop per value. These short runs describe this machine. For a speed comparison, collect a baseline and candidate on the same machine using the [benchmark procedure](../README.md).

| Mean time per workload | Three choices | Nine choices |
|---|---:|---:|
| 10,000 headless rounds | 332 ms | 320 ms |
| 10,000 headless rounds with callbacks | 1.23 s | 1.29 s |

In the three-choice run, the console workload averaged 2.09 s and application startup averaged 1.05 s. The separate 100-round Q-learning workload averaged 58.2 ms, or 64.7 ms with callbacks. Fresh training CLI startup averaged 5.05 s.

## Reproduce the runs

From the project root, choose fresh output paths:

```sh
uv run --locked rock-paper-scissors round-robin --policies fixed-rock,mirror-last,counter-last --rounds 1000 --repeats 3 --seed 42 --output artifacts/round-robin.json
uv run --locked matrix-benchmark --rounds 10000 --choices 3 --seed 42 --processes 2 --values 3 --warmups 1 --loops 1 --output artifacts/game-3.pyperf.json
uv run --locked matrix-benchmark --rounds 10000 --choices 9 --seed 42 --processes 2 --values 3 --warmups 1 --loops 1 --output artifacts/game-9.pyperf.json
uv run --locked matrix-diagnose --rounds 10000 --choices 3 --output artifacts/game-diagnostics.json
uv run --locked --group learning matrix-training-benchmark --processes 2 --values 3 --warmups 1 --loops 1 --output artifacts/training.pyperf.json
uv run --locked --group learning matrix-train diagnose --segments 5 --report artifacts/training-diagnostics.json
```

Each held-out evaluation case embeds its training and evaluation configurations. Train for the recorded segment count, export the table, then run frozen and adaptive evaluation with seeds 101, 102 and 103. See the [training walkthrough](../../packages/policy-support/docs/training-walkthrough.md).
