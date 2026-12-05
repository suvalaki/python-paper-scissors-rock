# Dataset support

Shared contracts for independent dataset projects, installed as `dataset-support`.
Core imports use only `game-engine` and the standard library. The optional
`settings` extra provides strict Pydantic Settings count validation.

- `FrozenHistory[RecordT]` implements the engine `HistoryReader`: immutable tuple,
  stable order, `tail(0)` empty, positive tails bounded by available history.
- `DatasetBuilder[RecordT, ProvenanceT]` returns a concrete typed
  `DatasetArtifact` containing the reader, provenance and validated `HistoryExtent`.
- `ActionPoint[ActionT]` records an ordinal and the actual domain action identity.
- `DatasetLimits` rejects oversized requests before allocating a history. Its
  configurable default is an allocation guard, not a performance target.

Counts are strict nonnegative integers; a complete finite artifact retains exactly
its declared record count. Individual records must also be immutable. No new
storage protocol, serializer, provider registry or persistent cache is introduced.
Persistent storage/caching strategies are later work (#52), using the engine's
existing storage capabilities. See [dataset architecture](../../docs/datasets-architecture.md).
