# Policy training

Start with the [end-to-end training and serialization walkthrough](../policy-support/docs/training-walkthrough.md)
for the command-to-backend flow, inference-table loading and checkpoint resume.
The reference below describes shared commands and artifact guarantees.

Dataset experiments now consume the engine HistoryReader through typed finite
action snapshots, causal cursors and chronological cold-start partitions. The
existing collector and learner update owners remain unchanged. See
[dataset training](../../docs/datasets-architecture.md) for APIs, source digests,
checkpoint/resume semantics, stock/projected inputs and dataset evaluation CLI.

This independent application owns tabular experiments, joint collection, portable
tables, checkpointing, evaluation and performance evidence. The engine owns no
optimizer. Policy support owns shared framework-free mechanics; policy-owned
factories assemble the same skrl backends used by online gameplay. See the
[architecture ownership table](../../architecture.md#14-engine-policy-support-and-training-ownership).

## Neural training

The existing `policy-train` command also trains and evaluates installed neural
policy instances. Select `policy-training[neural]` for PPO/DQN, or
`policy-training[tabular]` for the skrl table learners. Base settings and help
load without either backend. The workspace learning group selects both.

```console
uv run --locked --group learning policy-train train-neural --policy market-two-tower --episodes 20 --output artifacts/neural
uv run --locked --group learning policy-train evaluate-neural --policy market-two-tower
```

The named policy owns its task binding and packaged weights; datasets supply
source records, and the trainer owns collection, target splits and reports.
Neural checkpoints export inference weights and do not support exact training
resume. See the [usage guide](../../docs/train-market-rl.md) and
[input and package boundaries](../../docs/deep-learning-architecture.md).

## Commands

Use the locked workspace learning group:

```console
uv run --locked --group learning matrix-train train --segments 10 --table out/table.json --checkpoint out/checkpoint.json --report out/training.json
uv run --locked --group learning matrix-train resume --source out/checkpoint.json --segments 5 --table out/table.json --checkpoint out/checkpoint.json --report out/resumed.json
uv run --locked --group learning matrix-train evaluate-frozen --table out/table.json --report out/frozen.json
uv run --locked --group learning matrix-train evaluate-adaptive --table out/table.json --report out/adaptive.json
uv run --locked --group learning matrix-train diagnose --report out/diagnostics.json
uv run --locked matrix-game play --rounds 10 frozen-q-learning --path out/table.json
```

Defaults are Q-learning, H=1, alpha=.1, gamma=.9, epsilon=.1, seed 17, second player,
100 rounds per segment, alternating fixed-rock and mirror-last opponents. Pydantic
Settings/CliApp parse all commands. `--experiment` accepts the typed JSON settings
object; `POLICY_TRAIN_` environment fields are also supported. Explicit settings
are recorded in reports/checkpoints. For example:

```json
{"kind":"opponents","learner":{"kind":"sarsa","history":1},"rounds":100,"position":"first","opponents":[{"kind":"fixed","choice":"rock"},{"kind":"windowed-frequency","window":1}],"seed":17}
```

The game is configurable through ordered `actions`, `rewards` and `tolerance`;
the three-action preset is a default. Provide compatible opponents when changing
the catalogue. The console game currently uses that preset, so a custom-game table
is played through the engine API or a matching application. It is never relabelled
to make it fit. File CLI commands support textual/StrEnum action catalogues;
programmatic artifacts accept a caller-supplied typed action codec.

Named `opponents` and `self-play` experiment schemas express distinct ownership.
Self-play adds a `peer` learner setting and requires matching history domains and
precision initially. Its learners may use different algorithms, parameters and
discounts. Self-play snapshots are ordered FIRST, SECOND; opponent experiments
own one snapshot at the configured position. Opponent schedules contain existing
fixed/random/history settings, not opaque adaptive objects. Every scheduled
opponent is reconstructed at every segment from recorded settings and a derived
seed. All ten deterministic catalogue strategies are supported.

## Collection and failures

One `SegmentDriver` owns one core environment and one stock-wrapped Parallel
adapter. Both actions use the same completed snapshot. Each joint step produces
one sample per player; learner actors update their backend once, while policy
actors receive feedback through their own lifecycle. There is no second updater.
Learner bindings verify exact player, specification and encoder/table shape at
start. Drivers run once. Required updates are direct operations; logging/timing
callbacks cannot silently suppress them.

Round limits bootstrap the actual final history, then clear segment context.
True environment termination suppresses bootstrap, including at a coincident
limit. Missing delivery, uncertain mutation or execution failure quarantines
owned learners, closes the driver and makes the experiment uncheckpointable.
Secondary quarantine/close failures are attached to the original error. No
automatic replay or mid-segment resume is attempted. Confirmed progress remains
in the failed environment/backend for diagnosis.

## Artifacts and exact resume

`matrix-inference-v1` is strict UTF-8 JSON: exact ordered action labels and codec,
full matrix/tolerance, player/payoff convention, history schema and length,
shape/precision, objective/discount, values/visits, algorithm/parameters and producer
versions. Finite values, exact integral matrix identity, shape/memory budgets and
terminal rows are validated before learner allocation. Unknown fields, duplicate
JSON keys, incompatible identities, malformed/deep input and oversized files are
rejected. Structural JSON nesting is capped at 64 levels before decoding,
independently of interpreter recursion settings; brackets in strings are ignored.
Tables with zero or one terminal row round-trip; skrl learners require
the reserved row. No pickle is used. Frozen loaders live in policy support; their
builders/settings live in each concrete policy package and import no learner.

`matrix-training-checkpoint-v1` additionally records experiment/opponent settings,
next segment, all visits/update counters and each persistent learner's owned CPU
RNG bytes. Producer/trainer versions must match for exact resume. Only healthy,
completed segment boundaries are exportable. A continuation reconstructs the
schedule and fresh opponent context; self-play restores both retained learners.
Validation/restoration happens on a new local experiment, so a rejected checkpoint
cannot partially replace an existing one. The current experiment uses continuing
matrix environments, so counters must equal completed segments times round limit.

Writes use atomic replacement per file. The checkpoint is authoritative; table
and report files are independent outputs, not an all-files transaction. A later
write failure can leave the new valid checkpoint beside an older table/report.
Use distinct paths. File reads are capped at 128 MiB, and table/visit allocation
defaults to 64 MiB; neither cap is a performance target.

## Evaluation and measurements

Frozen and adaptive evaluation are separate commands. Each session starts from
the same source table; adaptive evaluation may then change its private copy.
Reports include source algorithm/parameters/producer versions and canonical table
SHA256, held-out seeds, opponent identity, player, undiscounted realized reward and
visited state/action coverage. The optimized objective remains discounted reward.
Source configuration/algorithm and full metadata must match. Reject explicit
random-opponent seed overrides, and adaptive learner overrides, which would defeat
held-out streams. Fixed behavior is intentionally repeatable. Evaluate compatible
artifacts for each player/game rather than altering metadata. Fixed and
matched-memory opponents precede the full catalogue; uniform random is a negative
control. Empirical returns are evidence, never a short-run guaranteed-win test.

```console
uv run --locked --group learning matrix-training-benchmark --output out/before.json
uv run --locked --group learning python -m pyperf show out/before.json --metadata
```

After making the change you want to measure, run the same workload again and compare:

```console
uv run --locked --group learning matrix-training-benchmark --output out/after.json
uv run --locked --group learning python -m pyperf compare_to out/before.json out/after.json
```

pyperf owns calibration, warmups, subprocess workers, repetitions, native result
storage and comparison. Optional process/value/loop/warmup flags pass through.
The two throughput cases measure fresh backend/environment assembly plus complete
segments, with and without callbacks. Startup measures CLI import/schema/help in
a fresh interpreter. Short smoke settings do not establish stable latency targets.
Callback diagnostics separately attribute decisions, action-to-tensor encoding,
joint collection (including history encoding/wrapping), required learner updates
and policy feedback. They verify exact counts, bounded samples, closed spans and
healthy telemetry. Memory is measured in a separate fresh experiment: tracemalloc
reports Python retention/peak and declared Q/visit/RNG bytes report native payload.
Neither measures full Torch allocator or process resident memory. No numerical
performance targets have been set.

Live collection and typed dataset-opponent consumption are implemented here.
Action-only inputs go through the sole collector; arbitrary historical behavior
cannot silently become on-policy SARSA experience. Persistent provider caching
and offline optimizers remain separate future work.

Run the full locked pre-commit suite, pytest/branch reports and all-package builds
as described in the [workspace quality checks](../../README.md#tests-and-quality-checks).

## Policy-owned game configuration

Shared experiment schemas require explicit actions/rewards. The concrete RPS
learned-policy projects own their inference settings and optional training code:
apps/rock-paper-scissors/policies/sarsa-policy and q-learning-policy. Each named
trainer validates its learner identity, including checkpoint resume. Shared RPS
schemas and mixed-learner compatibility settings live in the sibling policy-support
project; game definitions live in game-definition. The game CLI owns no trainer.
The Q policy supplies the existing matrix-train/rock-paper-scissors-train aliases
without narrowing their earlier mixed-learner behavior. See
[policy ownership](../../docs/policy-architecture.md).

ChronologicalSettings owns configurable target-date partitions. Registered app catalogues supply named model/dataset/input bindings. New neural exports record both selected input compatibility and consumed-example identity. The recorded adapter and raw dataset pipeline live below the trainer.
