# SARSA policy

This independent project owns adaptive `SarsaPolicy`, `SarsaPolicyBuilder`,
`SarsaPolicySettings`, and explicit `FrozenSarsaPolicy` evaluation. It uses the
shared framework-free feedback lifecycle and the optional typed skrl SARSA backend.
The engine has no learner dependency or update call.

```python
from game_engine.domain.choices import ChoiceCatalogue
from sarsa_policy.builder import SarsaPolicyBuilder

catalogue = ChoiceCatalogue(("rock", "paper", "scissors"))
policy = SarsaPolicyBuilder[str](seed=17).build(catalogue)
```

Register both its decision capability and feedback receiver with the runtime.
The first session binds public rules and player identity; pending opponent moves
are never inputs. The state is a bounded window of completed `(own, opponent)`
moves, including shorter startup histories. Defaults: H=1, alpha=.1, gamma=.9,
epsilon=.1, float32, limits of 100,000 states / 1,000,000 entries / 64 MiB numeric
table-plus-visits storage. These are configurable allocation guards, not timing
targets. H=0 is supported and does not force gamma=0.

SARSA reuses the exact next action drawn inside skrl's update, even on self-loops.
Repeated choose requests for one current observation do not redraw or update.
There is no forced first action: the configured policy selects from the opening
state. A cutoff bootstraps from its actual final context; true termination uses
the reserved zero row. Tables, visits and exploration state persist across sessions,
while each session starts with empty history and fresh decision identities.

`snapshot()` and `restore(snapshot)` are available only outside active sessions.
Restore can bind a new compatible policy. `reset_learned()` explicitly restores
the fresh model. A rejected first restore leaves the policy unbound and available
for another compatible game. Reset includes the initial random stream.
`policy.frozen()` returns a
`FrozenSarsaPolicy` over immutable table data, with deterministic catalogue-first
greedy ties and no parameter/visit updates. Frozen evaluation and settings import
without skrl/Torch. Portable JSON loading and the `frozen-sarsa --path` command are provided in T5.
Frozen-file settings/builders remain in this package.

Required feedback must correspond to a chosen decision. Missing committed feedback
or uncertain update/decision failures quarantine the policy; session cleanup cannot
make uncertain learned state healthy. Explicit reset/restore is required. A confirmed
cancellation with no missing commitment closes pending context without an update.
Snapshots retain catalogue order, exact matrix identity/tolerance, player convention,
history layout, objective, precision and algorithm parameters. Incompatible reuse
or restore is rejected.

## Settings and console

Install `sarsa-policy[settings,learning]` for standalone adaptive construction,
or select `--group learning` in this workspace. `settings` alone adds Pydantic
Settings; `learning` adds the skrl backend. The console's `rock-paper-scissors[learning]`
extra enables adaptive play; baseline console imports/help remain lightweight.

```console
uv run --locked --group learning matrix-game play --rounds 12 sarsa --history 1 --seed 17
uv run --locked --group learning matrix-game play --rounds 12 sarsa --precision float64 --epsilon 0.2
```

Policy arguments include history, discount, learning-rate, epsilon, precision,
seed, max-states, max-entries and max-bytes. `SARSA_` is the environment prefix.
The policy seed overrides the match fallback. Settings are frozen, reject unknown
fields, boolean counts/probabilities and nonfinite/out-of-range numbers. Large
history domains are rejected before allocation. Metadata rules are checked when
the session first supplies its full specification.

Run the complete configured quality gate with `uv run --locked --group learning
pre-commit run --all-files`. See the [catalogue](../README.md) and
[backend lifecycle](../../skrl-policy-support/README.md).

See [policy-training](../../policy-training/README.md) for export, validation,
checkpoint, evaluation and measurement commands.
