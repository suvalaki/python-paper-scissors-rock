# Dataset package group

Shared mechanics live in `packages/dataset-support`, outside this group.
Reusable provider implementations live here, including source-specific providers
such as stock closes. Their concrete game specializations mirror the exposed
providers under `apps/rock-paper-scissors/datasets/`. Each concrete provider or
specialization retains its own package/settings/builder/tests. This directory is
not an import package or a combined provider distribution. The design and
integration decisions are in [the dataset architecture](../../docs/datasets-architecture.md).

D1 implements `fixed-actions` and `seeded-random-actions`, each with optional
settings, a typed builder, provenance and tests. Their RPS bindings are separate
registered projects. `policy-trajectories` now materializes validated joint matrix histories in D2.
Stock transformations and the independently selected Yahoo loader are implemented
in D3, with a separate RPS stock binding. D4 training consumption uses the existing collector and committed source cursors. Shared contracts and the immutable engine-compatible reader are in
`packages/dataset-support`. Persistent caches remain later storage work (#52).

Dataset outputs expose the engine's `HistoryReader[RecordT]`. A read-only dataset
does not pretend to append. One-sided actions become game experience only through
an explicitly assembled materializer with a declared opponent, game and initial
state. Dataset imports and tests do not fetch external data or advance a shared
live environment.

`daily-market-news` adds causal daily bars and dated issuer announcements through
the same history contracts. The app-owned `rps-aapl-market-news` instance supplies
CSVs, source provenance and exchange/publication conventions.
[market-direction-examples](market-direction-examples/README.md) transforms typed
records into named numeric/text observations and separate future targets. These
providers stay independent of tensor frameworks and training code. The app binds
their outputs to generic neural policies and the existing trainer.
