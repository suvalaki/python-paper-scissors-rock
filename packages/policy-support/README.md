# Policy support

Shared implementation primitives for independently packaged matrix-game policies:

- `base.HistoryPolicy[ActionT]`: the combined decision/feedback lifecycle.
- `builders.base.HistoryPolicyBuilder[ActionT]`: matrix-specific typed construction.
- `memory/`: abstract cumulative and windowed memory components.
- `response.best_response`: exact expected-reward selection in catalogue order.
- `sample` and `validation`: completed player-relative data and continuity checks.
- `settings/`: optional generic settings contract and count validation.
- `tabular/`: framework-free finite-history encoding, nominal state IDs, numeric
  payload budgets, typed learner/prepared-decision/snapshot contracts, continuing
  objective and compatibility metadata. Concrete learners live in the optional skrl-policy-support project.

This library depends only on the game engine and Python's standard library.
Pydantic Settings is available through the optional `settings` extra and is not
imported by inference or builders. The library imports no concrete policy or app.

Every policy remains its own project under `packages/policies/`. See the
[catalogue](../policies/README.md) for algorithms, configuration, and progression.

For a complete example, read the [training and saved-policy walkthrough](docs/training-walkthrough.md).
It follows configuration, training rounds, serialization, validated loading,
frozen gameplay, evaluation and checkpoint resume, with RPS SARSA as an example
of the shared matrix-game contracts.

## Finite-history foundation

`JointHistoryEncoder` is pure and shareable. `encode`/`decode` map immutable,
player-relative `JointHistory` values to contiguous `StateId` values; `advance`
rolls a state forward without retaining the session log. Catalogue order determines
indices independently of an action identity's numeric value.

```python
from game_engine.domain.choices import ChoiceCatalogue
from policy_support.tabular.encoding.joint_history import JointHistoryEncoder
from policy_support.tabular.history import JointMove
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.space import HistorySpace

catalogue = ChoiceCatalogue(("left", "right"))
space = HistorySpace(2, 2, TableLimits(21, 42, 168))
encoder = JointHistoryEncoder(catalogue, space)
state = encoder.advance(encoder.initial, JointMove("left", "right"))
history = encoder.decode(state)
```

The domain includes all prefix lengths from zero through H. H=0 is memoryless;
it does not force discount zero. Construction checks state, entry and numeric
payload byte limits before expensive powers or table allocation. An optional
`ReservedTerminalRow` is included in those limits and is not a history context.
Byte budgets exclude Python object, allocator, matrix and process overhead. A
numeric backend additionally validates its index and representable-value ranges.

`TableMetadata` compares exact specification values/tolerance, catalogue order,
player convention, encoder schema, layout, precision and continuing objective.
Allocation limits are construction guards rather than compatibility identity.
`TableData`, added with T2, holds immutable typed values and visit counts for
safe snapshots and later frozen inference. It validates layout, finite numeric
values and the reserved terminal row, canonicalizing values to declared precision.
Portable inference-table serialization/validation lives in `artifacts/`;
learner algorithms and training checkpoint/schedule files remain outside this package.

The generic contracts in `tabular.contracts.base` combine action preparation,
committed-sample updates and typed snapshots without erasing state/action/snapshot
relationships. `LearningSample` requires explicit boundary facts.
`ContinuingDiscountedReward.bootstrap_discount` retains the configured discount
on a round-limit cutoff and returns zero for true environment termination.

## Ownership and portable artifacts

The engine owns public game/policy/feedback contracts and canonical state. This
library owns optional reusable policy implementation mechanics; it does not run
the game or maintain another canonical score. Both environment integrations reuse
the same finite-history encoder and learning data contracts here. Integrations
import support, never the reverse. See the [ownership rationale](../../architecture.md#14-engine-policy-support-and-training-ownership).

`artifacts/` provides bounded strict JSON inference tables, typed action codecs,
full compatibility validation, finite numeric data and atomic replacement. It
imports no Pydantic, Torch, skrl, integration or training module. Frozen table
builders/settings stay in each concrete policy package. The separate
[policy-training](../policy-training/README.md) application owns experiment
execution, exact-boundary RNG/schedule checkpoints, evaluation and measurements.
