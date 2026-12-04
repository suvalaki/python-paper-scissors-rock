# Seeded random actions

Proposed independent distribution `seeded-random-actions`, import
`seeded_random_actions`. No provider implementation or package manifest yet.

Owns `SeededRandomActionsSettings`, `SeededRandomActionsBuilder[ActionT]`, a
concrete uniform-series generator and dedicated tests. Settings use Pydantic
Settings: required nonnegative seed, nonnegative finite record count, and a
provider-specific literal identity/schema version. Construction also requires an
ordered `ChoiceCatalogue[ActionT]`. Portable caching additionally requires a
stable action codec/serialization identity; uncached in-memory generation does not.

The mirrored `apps/rock-paper-scissors/datasets/seeded-random-actions/`
specialization owns named RPS settings/builder/tests, binds the concrete catalogue
and chooses application defaults. It composes this provider's uniform generation,
seed handling and caching; this package never imports the concrete game.

Proposed build result: `DatasetArtifact[ActionPoint[ActionT], RandomProvenance]`
with an engine `HistoryReader`, exact extent, catalogue order, seed, RNG algorithm
and runtime/version identity. Use a private RNG, separate named streams when
composing players, and a documented sequence-version contract. Never seed a
process-global RNG. Do not claim cross-runtime bit identity without golden tests.

The series contains one player's choices, with no invented state or rewards.
It can target any compatible declared finite catalogue; catalogue compatibility
is checked at assembly. A joint materializer supplies the other player and owns
the fresh environment. Unlike a random policy, this provider materializes and
caches a finite, replayable action sequence before consumption.

Future files: `src/seeded_random_actions/{__init__,settings,builder,provider}.py`,
`py.typed`, `tests/test_settings.py`, `tests/test_series.py`, `tests/test_cache.py`,
and a registered `pyproject.toml`. Test zero length, catalogue order/non-numeric
identities, seed replay, prefix stability, independent streams, invalid sizes,
cache identity and absence of global RNG changes.
