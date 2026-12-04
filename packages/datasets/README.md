# Dataset package group

Shared mechanics live in `packages/dataset-support`, outside this group.
Reusable provider implementations live here, including source-specific providers
such as stock closes. Their concrete game specializations mirror the exposed
providers under `apps/rock-paper-scissors/datasets/`. Each concrete provider or
specialization retains its own package/settings/builder/tests. This directory is
not an import package or a combined provider distribution. The design and
integration decisions are in [the architecture proposal](../../docs/datasets-architecture.md).

The provider READMEs below are the current review scaffold. Only `dataset-support`
contains executable implementation. Fixed/random providers are parameterized by
the declared action type/catalogue; trajectory providers receive their compatible
game/policies. Stock providers compose a typed band classifier and choice mapper,
supporting three, five or other explicitly configured finite category sets.
Specializations supply the application's concrete choices, mappings, thresholds
and defaults while reusing those algorithms. They do not copy the provider code.
This replaces the earlier root `datasets/<domain>/` proposal. Generated
data/downloads/caches use separately configured storage directories.

| Future distribution | Owns | Current status |
|---|---|---|
| [dataset-support](../dataset-support/README.md) | Actually shared reader, contracts and eventual cache tools | Immutable reader and focused tests only |
| [seeded-random-actions](seeded-random-actions/README.md) | Seeded uniform one-player action series | API/ownership proposal |
| [fixed-actions](fixed-actions/README.md) | Repeated declared one-player choice | API/ownership proposal |
| [policy-trajectories](policy-trajectories/README.md) | Joint transitions produced by two supplied policies on a fresh owned environment | API/ownership proposal |
| [stock-close-actions](stock-close-actions/README.md) | Close validation and reusable percentage/classification/mapping pipeline; consumes injected strategies and loader | API/ownership proposal |

Each concrete provider will get its own settings, builder, source, typing marker,
tests and registered `pyproject.toml` when implementation is approved. There are
deliberately no package manifests here yet: root workspace registration, quality
configuration and dependency changes belong to the integrating owner. The one
implemented support component can be tested directly from its source path.

Dataset outputs expose the engine's `HistoryReader[RecordT]`. A read-only dataset
does not pretend to append. One-sided actions become game experience only through
an explicitly assembled materializer with a declared opponent, game and initial
state. Dataset imports and tests do not fetch external data or advance a shared
live environment.
