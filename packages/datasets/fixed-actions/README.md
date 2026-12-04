# fixed-actions

Independent installed distribution `fixed-actions`, import `fixed_actions`. Core generation
uses only the standard library, `dataset-support` and `game-engine`. Optional
`[settings]` adds its own Pydantic Settings model.

`FixedActionsBuilder[ActionT]` receives an ordered `ChoiceCatalogue[ActionT]`, finite record
count and required choice. `build()` returns
`DatasetArtifact[ActionPoint[ActionT], FixedProvenance[ActionT]]`. Arbitrary hashable
domain actions and catalogue order are preserved. Counts and allocation limits
are validated before generating records; zero records are valid.

The fixed choice must belong to the catalogue. Generation uses the canonical
catalogue instance, including when the supplied choice is an equal object.

No environment advances, observations or rewards are fabricated. Persistent caching
is later storage work (#52). The matching [RPS specialization](../../../apps/rock-paper-scissors/datasets/fixed-actions/README.md)
composes this implementation; this project never imports the application.
