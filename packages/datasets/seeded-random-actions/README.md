# seeded-random-actions

Independent installed distribution `seeded-random-actions`, import `seeded_random_actions`. Core generation
uses only the standard library, `dataset-support` and `game-engine`. Optional
`[settings]` adds its own Pydantic Settings model.

`SeededRandomActionsBuilder[ActionT]` receives an ordered `ChoiceCatalogue[ActionT]`, finite record
count and required seed. `build()` returns
`DatasetArtifact[ActionPoint[ActionT], RandomProvenance[ActionT]]`. Arbitrary hashable
domain actions and catalogue order are preserved. Counts and allocation limits
are validated before generating records; zero records are valid.

Every build starts a fresh owned `Random(seed)` stream. Repeated builds and
shorter prefixes agree; interleaved builders never share RNG state. Provenance
records the seed, Python implementation/version and sequence schema. Exact
cross-runtime sequences require pinning that runtime or retaining the artifact.

No environment advances, observations or rewards are fabricated. Persistent caching
is later storage work (#52). The matching [RPS specialization](../../../apps/rock-paper-scissors/datasets/seeded-random-actions/README.md)
composes this implementation; this project never imports the application.
