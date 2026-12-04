# Dataset support

Shared implementation mechanics for independent dataset packages. This scaffold
depends on the engine and the standard library only. It imports no provider,
training app, numerical framework, settings framework or download client.

Implemented public API:

- `dataset_support.FrozenHistory[RecordT](records: tuple[RecordT, ...])` implements
  the existing `HistoryReader[RecordT]` protocol. `snapshot()` preserves order;
  `tail(0)` is empty, positive limits return the latest available records and
  invalid limits raise `ValueError`, consistently with `InMemoryHistory`.
- Construction requires a tuple. The reader freezes the collection, not arbitrary
  objects inside it; providers must supply immutable validated domain records.

No duplicate storage protocol, provider registry, settings hierarchy, serializer
or cache implementation is introduced. Proposed artifact/build contracts and
content-addressed caching await review in [the proposal](../../docs/datasets-architecture.md).
Future shared protocols belong in `base.py`; the concrete reader has its own
`frozen_history.py` module and reuses the engine's contract directly.

This source tree is not yet an installable distribution. After approval, its
owner adds `pyproject.toml`, registers `dataset-support` with uv and includes its
source/tests in the repository quality configuration. A temporary source path is
only for the focused scaffold checks, not an application integration mechanism.
