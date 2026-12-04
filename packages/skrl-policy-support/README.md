# skrl learner support

`SarsaBackend[ActionT]` and `QLearningBackend[ActionT]` implement the shared
`SessionBackend` / `LearnerBackend` contracts. Each owns one published skrl agent,
one registered table Parameter, visit counts and a CPU Torch generator. The
algorithm formulas are provided by skrl 2.1.2 through `record_transition` followed
by `post_interaction`; this package implements no replacement update kernel.

The lifecycle is explicit:

1. Construct with compatible `TableMetadata`, a `HistorySpace` reserving a zero
   terminal row, validated `LearningParameters`, and an optional seed.
2. `begin(session)` resets only segment context, retaining values, visits, update
   count and the random stream. A new segment needs a fresh session identity.
3. `prepare(decision, state)` returns a typed `PreparedDecision`. Repeating the
   same request returns the cached action without a draw.
4. `learn(sample)` requires the matching prepared action and next expected
   decision, and performs exactly one library update. SARSA hands off the action
   sampled inside that update. Q-learning selects its next behavior action after
   the maximum-value update. Bootstrap uses the actual final state at a cutoff;
   a true terminal uses the reserved zero row without advancing exploration RNG.
5. `finish()` abandons pending context after cancellation. Ended segments are
   already idle. Learned values and persistent counters remain intact.
6. `snapshot()` / `restore()` operate at an idle safe boundary. Snapshots contain
   immutable table data, visits, parameters, algorithm, updates and cloned random
   state. Restore validates compatibility and RNG state before changing values.

Uncertain library failures quarantine the backend. `finish()` does not clear a
fault; an explicit restore from confirmed data is required. Invalid inputs are
rejected before updates, and duplicated/out-of-order samples cannot update twice.
Owners call `quarantine()` if required feedback was lost after commitment;
`finish()` alone is appropriate only for a confirmed cancellation boundary.

The table's precision is explicit (float32 or float64), and state indices fit the
common signed int32 domain. Preflight includes both Q payload and dense int64
visit counts in the configured byte limit. Temporary snapshot/allocation overhead
is additional. Shared `TableData` validates dimensions, finite representable
values, visit counts and the zero terminal row, canonicalizing numeric values to
their declared precision. It is available without skrl or Torch for later frozen
evaluation. Serialization/artifact applications are introduced in T5.

Each model samples from its own `torch.Generator`; constructing or interleaving
backends does not change the ambient Torch RNG. All owned allocations explicitly
select CPU, independently of Torch's ambient default device. Static epsilon/rate/discount and
update counts are checkpointed. Library writers/checkpoints are disabled, and the
facade clears public `tracking_data` after each interaction: released skrl still
appends timing samples with its writer off. Application callbacks will own
diagnostics rather than retaining an unbounded hidden timing list.

This package contains no concrete game policy or environment driver. Online
policies and the training collector reuse the same backend with one update owner.
The optional `learning` group selects it for all quality/coverage/CI checks.
The engine, existing policies and CLI distributions remain independent.

See the [implementation plan](../../docs/tabular-implementation-plan.md),
[SARSA](https://skrl.readthedocs.io/en/latest/api/agents/sarsa.html),
[Q-learning](https://skrl.readthedocs.io/en/latest/api/agents/q_learning.html) and
[tabular model API](https://skrl.readthedocs.io/en/latest/api/models/tabular.html).
