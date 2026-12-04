# Tabular T5 evidence

These reports describe working-tree source snapshots; each records configuration
and producer identity. They are empirical execution evidence, not numerical
acceptance targets. Later application packaging changes should generate new
reports rather than relabel these fingerprints.

- `t5-pyperf.json`: native pyperf, two processes, three measured values per process,
  one warmup and one loop. Fresh 100-round Q-learning experiments with/without
  callbacks plus fresh-process CLI startup. The retained suite warns about jitter
  and limited startup sampling; it cannot establish stable performance or an SLO.
- `t5-diagnostics.json`: five segments of 100 rounds, bounded callback samples, exact
  operation counts, separate Python allocation retention/peak and declared
  Q/visit/RNG payload. Native Torch allocator/process overhead is excluded.
- `t5-evaluation.json`: 24 cases covering SARSA/Q-learning, both positions,
  cyclic three-choice and noncyclic two-choice/magnitude3 matrices, and training
  seeds 11/17/23. Each trains six segments of 30 rounds against fixed/matched-memory
  opponents, then evaluates all 12 catalogue opponents with held-out seeds 101/102/103
  using both frozen and independently adapting copies: 1,728 sessions total.
  Three persistent adaptive-self-play runs are reported separately. The last
  catalogue opponent is uniform random, a negative control; no win-rate assertion
  or general convergence claim is made.

Reproduce timings and diagnostics through the typed commands:

```console
uv run --locked --group learning matrix-training-benchmark --output out/pyperf.json --processes 2 --values 3 --warmups 1 --loops 1
uv run --locked --group learning matrix-train diagnose --segments 5 --report out/diagnostics.json
uv run --locked --group learning python -m pyperf show benchmarks/reports/tabular/t5-pyperf.json --metadata
```

Every evaluation case embeds its full training/evaluation settings and segment
count. Recreate a case using `OpponentExperiment.model_validate`,
`Experiment(settings).train(count)`, `inference(run.snapshots()[0])` and
`evaluate(evaluation_settings, artifact, (101,102,103), FrozenEvaluation())` or
`AdaptiveEvaluation()`. Each adaptive evaluation starts from the source table
again. Use the recorded settings with `matrix-train train` and the corresponding
`evaluate-frozen` / `evaluate-adaptive` commands for file-based reproduction.
Exact learner/version pinning comes from `uv.lock`; source fingerprints include
the workspace's Python sources/configuration, including concurrent uncommitted
dataset scaffolding when present during measurement.

Use pyperf's native `show`, `stats`, `hist`, `dump` and `compare_to` commands for
analysis. Do not calculate timing comparisons from the diagnostic recent-window
quantiles or interpret short samples as an optimization decision.
