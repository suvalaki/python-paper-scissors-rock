# Q-learning policy

This independent project owns `QLearningPolicy`, `QLearningPolicyBuilder`,
`QLearningPolicySettings`, `QLearningBackendFactory`, and `FrozenQLearningPolicy`.
It uses the same validated generic lifecycle as SARSA, with the published skrl
Q_LEARNING agent performing maximum-next-value updates. Its next exploratory
behavior action is selected after the update, independently of the maximum target.
No update formula is copied into this package or the engine.

```python
from game_engine.domain.choices import ChoiceCatalogue
from q_learning_policy.builder import QLearningPolicyBuilder

catalogue = ChoiceCatalogue(("rock", "paper", "scissors"))
policy = QLearningPolicyBuilder[str](seed=17).build(catalogue)
```

Register decision and feedback capabilities with the game runtime. Each session
starts with empty bounded `(own, opponent)` history, while values, visits and
exploration state persist on the policy instance. Repeated current-observation
requests return the same prepared action. The learner chooses its opening action;
there is no forced catalogue opening. Ties in greedy evaluation select the first
catalogue entry. `discount=0` is the immediate-reward value baseline; larger
discounts optimize the selected continuing task. A round budget remains a cutoff
that bootstraps its actual final observation; true termination does not bootstrap.

Default H=1, alpha=.1, gamma=.9, epsilon=.1, float32. Numeric limits are 100,000
states, 1,000,000 entries and 64 MiB table-plus-visits payload, configurable before
allocation. They are memory guards, not performance targets. H=0 and float64 are
supported. State IDs follow catalogue order, not numeric domain action identity.

Use `snapshot()` / `restore(snapshot)` outside active sessions and
`reset_learned()` for an explicit fresh model. A rejected first restore leaves the
policy unbound; incompatible algorithm, metadata or parameters cannot poison it.
Missing committed feedback or uncertain update failures quarantine the policy
until explicit reset/restore. Confirmed cancellation adds no synthetic update.

`policy.frozen()` returns an explicit greedy `FrozenQLearningPolicy` over immutable
`TableData`. It does not update values/visits or import Torch/skrl. T5 provides portable JSON artifacts and the `frozen-q-learning --path` CLI command.
Frozen file settings/builders remain in this package; the training app is optional.

## Settings and console

Install `q-learning-policy[settings,learning]` or use the workspace learning group.
The optional settings extra uses Pydantic Settings; the learning extra selects the
backend. CLI help and baseline imports remain independent of learning frameworks.

```console
uv run --locked --group learning matrix-game play --rounds 12 q-learning --history 1 --seed 17
uv run --locked --group learning matrix-game play --rounds 12 q-learning --discount 0 --epsilon 0.2
```

Arguments are history, discount, learning-rate, epsilon, precision (`float32` /
`float64`), seed and max-states/max-entries/max-bytes. `Q_LEARNING_` is the policy
environment prefix. Its seed overrides the match fallback. Settings are frozen,
reject unknown fields, booleans in numeric settings, nonfinite values and invalid
ranges. Whole-domain size preflight occurs before importing the optional learner.

Run `uv run --locked --group learning pre-commit run --all-files` for configured
tests/coverage and quality checks. See the [catalogue](../README.md),
[SARSA progression](../sarsa-policy/README.md) and
[shared backend](../../skrl-policy-support/README.md).

See [policy-training](../../policy-training/README.md) for export, validation,
checkpoint, evaluation and measurement commands.
