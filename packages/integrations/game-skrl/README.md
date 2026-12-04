# skrl collection bridge

`wrap_parallel(matrix_parallel)` constructs the published skrl 2.1.2
`PettingZooWrapper` through `wrap_env(..., wrapper="pettingzoo")`. The stock
wrapper owns observation/action/reward tensor conversion. This package validates
its boundary and exposes `TensorCollection[ActionT]`:

- `reset(seed=None)` returns `PlayerPair[StateId]` for empty history contexts.
- `step(PlayerPair[Tensor])` returns both typed `LearningSample[StateId, ActionT]`
  values for one committed joint interaction.
- `state()` returns a CPU int32 `(1, 2)` tensor of both completed history IDs.
  It is a global public view, separate from each actor's observation.
- `close()` is idempotent and permanently closes this collection and its target.

Action tensors must be CPU int32/int64, strided, exactly `(1, 1)` and in catalogue
range. Observations from stock must be CPU int32 `(1, 1)`, rewards float32
`(1, 1)`, and flags boolean `(1, 1)`. Cardinalities may not exceed `2**31`.
Matrix rewards must fit float32 without overflow or nonzero underflow. Rounding
within that range is expected: the bridge verifies the stock rounded reward,
then retains the original core `Reward` in the domain sample. Later learner
backends own their numeric conversion; reporting can retain original game values.

`RequestedReset`, a public PettingZoo wrapper, supplies the requested seed to the
target on every reset. It overrides stock's internally selected first-reset seed
without changing skrl private fields or global random state. `None` requests an
unseeded reset. Stable Gymnasium spaces are seeded with local NumPy SeedSequence
values. No policy action selection occurs here.

Wrapping transfers exclusive ownership to one collection. Duplicate collection
claims are rejected. Do not drive the original Parallel/core environment or a
match runtime concurrently. Snapshot checks detect outside reset/step operations
and quarantine the collection before another sample can use stale context. The
API is synchronous and is not a concurrent driver service.

Rejected action tensors leave the ready environment unchanged. Any exception
during a stock reset/step/state query leaves the collection faulted; a successful
explicit reset is required before reuse. A post-commit conversion failure retains
the committed core progress but returns no sample and never retries the round.
No learner updates or training loop are implemented here.

The original final history observations survive termination and truncation. A
true ending wins when it coincides with a round cutoff. Backend-specific terminal
row mapping belongs to the learner adapter, not this bridge.

## Development and CPU dependencies

Use the repository's uv lock and explicit PyTorch CPU index:

```console
uv sync --locked --group learning
uv run --locked --group learning pre-commit run --all-files
uv lock --check
uv build --all-packages
```

The `learning` development group is optional; the engine, policy support and CLI
distributions have no dependency on either integration. Full quality hooks and
Windows/Linux CI explicitly select this group; integration tests are never
silently skipped. The verified set is Python 3.13, skrl 2.1.2, CPU Torch 2.15.0,
PettingZoo 1.28.0, Gymnasium 1.4.0 and NumPy 2.5.5. A wheel consumer outside the
workspace must also select the appropriate CPU Torch package index.

See [stock wrapper documentation](https://skrl.readthedocs.io/en/latest/api/envs/multi_agents_wrapping.html)
and the [Parallel adapter](../game-pettingzoo/README.md).
