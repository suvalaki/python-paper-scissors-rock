# Dataset architecture

A recorded move becomes useful across games and experiments when its producer states what was observed, how it was derived and which choices it can represent. Providers own that evidence. Training owns how a sequence is partitioned and consumed. The engine supplies the history interfaces and computes rewards for the actions actually played.

A dataset is a provider of game data for use offline.

## Providers and game bindings

The consumer needs to know whether a record contains one side's choices or an entire committed transition. The distinction determines what can be reused in a new experiment.

<div align="center">

| Provider | Output and design decision |
|---|---|
| Fixed and seeded-random actions | Generate finite one-sided sequences against an explicit catalogue. The builder records the configuration needed to reproduce the source. |
| Policy trajectories | Fresh policy instances play both sides of a matrix game through an engine session plan. The provider validates complete joint histories by replaying the matrix before publication. A new experiment can explicitly project one player's choices from one segment. |
| Stock-close actions | A classifier maps price changes to finite bands. A separate mapping assigns bands to choices. Explicit thresholds, price basis and mappings preserve the meaning of an action across catalogues. |
| Yahoo Finance prices | A separately installed loader supplies normalized prices and calendar assumptions. The stock transform can therefore operate on supplied records independently of the network. A retrospective snapshot records its inputs and cannot establish what prices were available in real time. |

</div>

Shared record shapes and finite readers live in [dataset-support](../packages/dataset-support/README.md). Each [reusable provider](../packages/datasets/README.md) owns its settings and builder. [RPS bindings](../apps/rock-paper-scissors/datasets/README.md) supply Gesture, the game specification and source-specific configuration. Separate packages keep market dependencies out of normal gameplay.

Persistent provider caches, prior-history initialization, adaptive trajectory generation with restored policy state, and offline learning from logged rewards remain outside the implemented path.

## Price history and news

`daily-market-news` publishes typed daily `MarketSession` histories with file
digests, ticker, time zones and news availability provenance. The separate
app-owned `rps-aapl-market-news` dataset packages the historical sample; neither provider
imports a policy, trainer or tensor framework. Date-only announcements become
eligible after the entire publisher-local date ends and join one eligible
trading interval. Empty periods remain empty.

`market-direction-examples` transforms these records into named numeric/text
observations and separate future direction targets. The application binds fields
to a compatible policy schema and selects a reward strategy. Model packages own
encoders; the trainer owns chronological partitions, fitting and evaluation. See the
[neural boundaries](deep-learning-architecture.md) and
[source notes](../apps/rock-paper-scissors/datasets/aapl-market-news/src/aapl_market_news/fixtures/README.md).

## Input and dependency boundaries

`dataset_support.series.base.ActionRecord[ActionT]` describes the minimum
one-sided record: ordinal and actual action. An engine `HistoryReader` of fixed,
random or stock records satisfies it. `ActionSeries.from_history` checks finite
extent, contiguous ordinals, catalogue membership and a declared action codec,
then retains an immutable action snapshot. Arbitrary action types remain generic
through `ActionSeries[ActionT]` and `SeriesActor[ActionT]`.

`ActionSeriesSettings.from_history` explicitly encodes that snapshot into the
string action identities supported by the current training application. It
records the codec identity, catalogue order, actions, required `SourceReference`
and SHA-256. This digest identifies training inputs and the declared reference;
it does not authenticate the vendor, certify price vintages or replace the full
upstream stock/trajectory provenance. Keep upstream artifacts when those research
claims matter. No `repr`, process hash or implicit catalogue-index codec is used.

Raw joint histories are not one-sided records or off-policy learner samples.
They are rejected as unsupported offline Q/SARSA input. The explicit
`project_player_actions` helper may select one player from one validated,
contiguous complete trajectory segment. It preserves those recorded actions as
an exogenous opponent sequence; the original reactive policy is not rerun.
Old rewards, observations and learner samples are never replayed. The live
collector computes new game outcomes against the learner's actual choices.
The projector checks segment/ending boundaries; the producer remains responsible
for full game-semantic validation of its joint history.

<div align="center">

```mermaid
flowchart LR
    Providers[Independent dataset providers] --> Reader[Engine HistoryReader]
    Reader --> Snapshot[Typed finite action snapshot and digest]
    Snapshot --> Plan[Training SeriesPlan]
    Plan --> Source[Private SeriesActor cursor]
    Plan --> Learner[Existing LearnerActor]
    Source --> Collector[Existing SegmentDriver]
    Learner --> Collector
    Collector --> Bridge[game-skrl / game-pettingzoo]
    Bridge --> Environment[Engine environment]
    Collector --> Feedback[Committed transition delivery]
    Feedback --> Source
    Feedback --> Learner
    Learner --> Backend[Existing skrl update owner]
```

</div>

## Playback in the existing application

Portable action snapshots, their codec, source digest and chronological
partitions now live in `dataset-support.series`, below both play and training.
`game_cli.playback` consumes those schemas without importing the trainer. The
existing RPS Play and Watch commands and TUI setup screens accept a file,
partition and offset, clamp the match to the remaining records and advance the
cursor only after matching committed feedback. The engine computes new rewards
against the actual live choice. Playback does not replay logged rewards or
perform DQN experience replay.

## Cursor and commitment

The source is privileged driver data. Neither the full reader nor a future
action is included in a learner observation. `SeriesActor` starts once from an
empty context with the matching catalogue and table shape. It prepares an action
for the exact decision, permitted observation and encoded state. Repeating that
request returns the same pending action without consuming another record.

Only matching committed delivery advances the cursor. Decision/state/action,
reward/player-view successor and factual segment boundary are checked. An
interior cutoff/termination or final continuing record is rejected. A completed
actor consumes exactly its declared interval and retains the final observation
and boundary; it cannot start again. On uncertain collector failure, both actors
are quarantined. A pending source choice never silently advances or skips.

<div align="center">

```mermaid
stateDiagram-v2
    [*] --> Unstarted
    Unstarted --> Ready: matching cold start
    Ready --> Pending: prepare current action
    Pending --> Pending: same request / invalid delivery rejected
    Pending --> Ready: matching committed delivery / cursor + 1
    Ready --> Finished: complete interval and matching final observation
    Unstarted --> Faulted: quarantine
    Ready --> Faulted: quarantine
    Pending --> Faulted: quarantine
    Finished --> [*]
    Faulted --> [*]
```

</div>

The existing collector remains the sole live environment driver and delivery
owner. Continuing discounted reward is unchanged: an N-round limit is a cutoff
with genuine final observation and bootstrapping, while real termination takes
precedence. SARSA's prepared next-action handoff remains inside its learner; it
does not consume another opponent record after the source interval ends.

## Chronology and evaluation

`PartitionSettings` requires ordered, disjoint half-open train/validation/test
ranges. Explicit gaps are supported. Every range must fit the snapshot and contain
complete equal-sized segments under the current round setting. Each segment has
a new environment and cold policy context; learner parameters persist during
training. `ColdStartContext` is the only supported context recipe. Prior-history
warm starts and arbitrary offline updates remain unsupported.

Choose market chronology before fitting features/thresholds; thresholds/mappings
remain explicit frozen inputs. The consumer cannot prove how an externally chosen
threshold was fitted. Backward price predecessors remain declared in the stock
artifact; supervised feature/target spans may require their own purge/embargo.
No future action is exposed as a pre-commit feature, and no cross-partition warm
context is inferred from an in-memory history.

Training preflights the entire requested segment count before any update. Source
exhaustion rejects the request while preserving a healthy checkpoint boundary.
Held-out evaluation selects validation or test explicitly, validates source-table
compatibility and distinct held-out seeds, and creates fresh cursors/contexts.
Frozen evaluation leaves the source table unchanged. Adaptive evaluation starts
each segment from the same exported table and updates only that local learner.
The immutable source is prepared once per evaluation call and shared between
independent cursors; no full-source copy/hash occurs per round or segment.

## Checkpoints and commands

Existing safe-boundary checkpoints embed dataset experiment configuration,
including the exact bounded action snapshot, digest, partitions, context recipe,
round count and source reference. The cursor at a healthy boundary is exactly
`train.start + next_segment * rounds`. Resume validates source digest, game/action
order, learner counters, versions and finite capacity before restoring. No source
is redownloaded, and no second persisted cursor can disagree with that equation.
This is experiment state, not a provider-local persistent history cache.

`train`, `resume` and `diagnose` accept the `dataset` experiment kind. The
concrete RPS policy packages supply their own dataset experiment defaults. The
generic trainer and policy-owned training CLIs expose `evaluate-dataset-frozen` and
`evaluate-dataset-adaptive` with required experiment and held-out partition,
table/report paths and seeds. Enum partition arguments are `VALIDATION` or `TEST`.
Pydantic validates required fields after whole JSON objects and dotted options
are merged. Missing or incompatible input still fails before training.

Tests cover fixed/random/stock/projected histories, both learners and roles,
prefix causality, exact resume/export, corrupted digests, finite exhaustion,
numeric terminal/cutoff semantics, pending delivery failures, type rejection,
private evaluation preparation and actual console commands. Persistent caching
and Postgres/PyArrow/Hugging Face storage strategies remain issue #52.

Concrete training setup and entry points live beside each RPS policy instance,
with shared game schemas outside the console package. The game CLI owns no
training module. See [policy ownership](policy-architecture.md).
