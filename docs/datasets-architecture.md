# Dataset providers and historical experience

Status: D1-D4 implement shared support, fixed/random series, matrix trajectories,
stock transforms, an isolated Yahoo loader, separate RPS bindings and causal
training consumption. Persistent storage/caching is later work. This document
builds on [the engine architecture](../architecture.md), [the tabular plan](tabular-implementation-plan.md),
the engine's [history capabilities](../packages/game-engine/src/game_engine/contracts/history/base.py),
[policy support](../packages/policy-support/README.md), [game-pettingzoo](../packages/integrations/game-pettingzoo/README.md)
and [game-skrl](../packages/integrations/game-skrl/README.md).

## Application integration status

The application/library refactor now provides `packages/game-cli`,
`packages/game-benchmarks` and `apps/rock-paper-scissors`. The application has
[mirrored specializations](../apps/rock-paper-scissors/datasets/README.md)
and [partition recipes](../apps/rock-paper-scissors/datasets/partitions.md).
Fixed/random specializations now have registered settings/builders/tests.
The trajectory specialization is implemented in D2; stock transforms and optional Yahoo composition are implemented in D3. No thresholds or action mapping has been selected. The approved market-loader
implementation reuses yfinance in its own optional distribution. The original D0 reader and
proposal below remain intact; the proposed integration section records that
proposal's stage context. Generated artifact/cache storage is kept separate.

## Recommended boundaries

Use `packages/datasets/` for reusable provider implementations, including providers
with source-specific knowledge such as stock prices. Use
`apps/rock-paper-scissors/datasets/` for their explicitly named rock-paper-scissors
specializations. These are grouping directories. Shared mechanics live separately in `packages/dataset-support`, matching
`packages/policy-support`. Each concrete dataset or loader
remains an independent distribution with its own settings, builder and tests. Support
contains only demonstrated shared contracts, readers and future storage tools.
There is no combined provider package, global registry or dataset dependency in
the engine. In particular, market clients, NumPy, Torch and download frameworks
remain outside the engine.

### Reusable providers and mirrored game specializations

Here, generic means reusable across compatible target games. A stock provider may
know about trading sessions, prices and percentage changes; it must not import
rock-paper-scissors actions or assume that every game has three choices. A
matrix-policy trajectory provider still explicitly requires matrix observations
and feedback policies. Source-domain knowledge and declared environment contracts
are compatible with reuse; neither implies support for arbitrary environments.

Each exposed game dataset has a corresponding specialization under the concrete
application, mirroring its provider name. A specialization owns the concrete
choice type/catalogue, category-to-choice mapping, selected threshold recipe,
policy/game assembly where needed and application defaults. It has its own named
settings/builder and tests. It composes the generic implementation rather than
copying algorithms, downloads, caching or validation. A new source provider does
not require a game specialization until that game exposes it.

For example, fixed/random providers retain their generic `ActionT` contracts and
finite catalogue inputs. Their rock-paper-scissors builders bind `ActionT` to the
application's choice type. The stock specialization additionally composes a band
classifier and an exhaustive band-to-choice mapping. The trajectory specialization
supplies its game definition and policy factories. Existing generic contracts do
not need an arbitrary-record redesign merely to support another choice game.

Recommended eventual layout:

```text
packages/dataset-support/               # shared reader/contracts/cache tools
packages/datasets/
  fixed-actions/
  seeded-random-actions/
  policy-trajectories/
  stock-close-actions/                   # reusable percentage/band/action pipeline
  <source>-prices/                       # independent loader package, if selected
apps/rock-paper-scissors/datasets/
  fixed-actions/                         # typed game specialization
  seeded-random-actions/                 # typed game specialization
  policy-trajectories/                   # game and policy assembly
  stock-close-actions/                   # selected bands and concrete choice mapping
```

Mirrored directory basenames do not imply identical distribution/import names:
application specialization packages use explicit names such as
`rps-stock-close-actions` / `rps_stock_close_actions`, with
`RpsStockCloseActionsSettings` and `RpsStockCloseActionsBuilder`. Each concrete
specialization gets its own manifest/settings/builder/tests when implemented;
D1 registers the fixed/random manifests and concrete bindings; remaining
providers are still planned. An
application composition that only supplies settings still reuses the same generic
provider and does not invent a second generator implementation.

This supersedes the earlier proposed root `datasets/<domain>/` placement. The
root grouping is unnecessary for these game specializations. Materialized
downloads, generated histories and runtime caches use separately configured
artifact/cache directories; small checked-in fixtures stay with their owning
package's tests. Support, fixed/random providers and matrix trajectories now have registered implementations.

| Component | Owns | Excludes |
|---|---|---|
| Engine | `HistoryReader`, `HistoryWriter`, `HistoryStore`, immutable game records and canonical reward/state evolution | Dataset selection, caches, downloads, policy updates |
| `dataset-support` | Immutable finite reader now; reviewed typed artifact/provenance and shared cache primitives later | Concrete providers, game-specific transformations, policy or app imports |
| `seeded-random-actions` | Finite uniformly sampled one-player actions from a declared catalogue | Opponent, rewards, observations or environment stepping |
| `fixed-actions` | Finite repetition of one compatible choice | File loading or joint experience |
| `policy-trajectories` | Joint histories materialized by running two supplied policies on its fresh owned environment | Training schedules, concrete policy dependencies or update kernels |
| `stock-close-actions` | Daily-price normalization/validation, percentage changes and injected typed classification/mapping strategies | Concrete game's choices, fixed choice count, trading reward model or automatic joint history |
| Each future price-loader package | One named external source adapter, settings/builder and source schema | Other services or game semantics |
| Each game dataset specialization | Concrete typed choices, mappings, threshold recipes/defaults and game-specific assembly using its corresponding reusable provider | Duplicated provider algorithms, downloads or caching |
| Application assembly | Concrete choices, game binding, factories, split plans, data access authorization, retention and run artifacts | Another copy of a learner update formula |

Dependencies point toward contracts; the engine never imports a dataset. Dashed
edges below are proposed optional application assembly, not current imports.

```mermaid
flowchart LR
    App[Application assembly] -. selects .-> Binding[Mirrored game dataset specialization]
    Binding -. composes .-> Random[seeded-random-actions]
    Binding -. composes .-> Fixed[fixed-actions]
    Binding -. composes .-> Traj[policy-trajectories]
    Binding -. composes .-> Stock[stock-close-actions]
    Binding -. supplies .-> Mapping[Typed bands and game choice mapping]
    Stock --> MappingAPI[Stock classification and mapping contracts]
    Mapping --> MappingAPI
    App -. injects .-> Loader[One independent price loader]
    Loader --> PriceAPI[Stock package loader contract]
    Stock --> PriceAPI
    Random --> Support[dataset-support]
    Fixed --> Support
    Traj --> Support
    Stock --> Support
    Support --> Engine[game-engine contracts]
    Traj --> Engine
    Traj --> PolicyAPI[Engine feedback-policy contracts]
    Train[policy-training] -. reads approved artifacts .-> Support
    Train --> PS[policy-support learner contracts]
    Train --> GS[game-skrl]
    GS --> PZ[game-pettingzoo]
    PZ --> Engine
    PS --> Engine
```

## Three different data capabilities

1. **One-sided exogenous action series.** Random, fixed and market-derived actions
   say what one player did, in order. They have no justified game reward,
   observation, opponent action or next observation. A fixed opponent action is
   still not the learner's selected action.
2. **Materialized joint history.** A declared game, initial/reset recipe, other
   player's policy/series and a sole driver produce real engine transitions.
   This can serve feedback/history analysis and, after validated encoding,
   learning. A sequence of joint choices alone is still insufficient for a
   stateful environment without its initial state and transition rules.
3. **Learner samples.** A player-relative encoder converts complete transitions
   and factual boundaries into the existing `LearningSample[StateId, ActionT]`.
   The encoder schema, H, action order and payoff convention are part of identity.
   A generic history reader cannot prove sample completeness by itself.

Do not cast an action reader into a transition reader, invent zero rewards, or
silently seed a live engine's scores/context by inserting old records into its
history store. Historical context initialization needs a separate future contract
that aligns environment state, policy memory and encoder state; it is not present
today. Reading a dataset alone must not advance an environment.

```mermaid
flowchart TB
    Fixture[Immutable local prices or explicit source snapshot] --> Delta[Validated percentage changes]
    Delta --> Bands[Injected causal band classifier]
    Bands --> Map[Game specialization's typed choice mapping]
    Map --> Series[One-player action HistoryReader]
    Random[Seeded random or fixed generation] --> Series
    Series --> Compose[Declared series plus opponent plus game and initial recipe]
    Policies[Two supplied reconstructible policy factories] --> Driver[One materialization driver]
    Compose --> Driver
    Driver --> Fresh[Fresh exclusively owned environment]
    Fresh --> Complete[Joint Transition plus RoundBoundary]
    Complete --> Store[Append through HistoryWriter during construction]
    Store --> Freeze[Validate then publish immutable HistoryReader and manifest]
    Freeze --> Split[Chronological partition and context plan]
    Split --> Encode[Player-relative causal encoder]
    Encode --> Consumer[Supported policy-owned learner or analysis consumer]
```

Materialization is an explicit build operation. It may use the engine runtime
with properly registered feedback receivers, or a reviewed dedicated collector,
but never both on the same instance. It receives a fresh environment factory,
not an already-owned live environment. If using the optional Parallel/skrl path,
its ownership claim is transferred once and all stepping goes through that
collection. Current wrappers detect outside mutation; bypassing them is invalid.
The first trajectory implementation should reuse engine lifecycle delivery with
reconstructible nonadaptive/frozen policies. Cache-hit reads run no policies.

## Proposed typed contracts

The initial public reader is
`dataset_support.FrozenHistory[RecordT]`, an immutable tuple-backed implementation
of the existing `HistoryReader[RecordT]`. It has no append. `snapshot()` returns
all records in order and `tail()` has exactly the engine's zero/positive/invalid
limit semantics. Individual records must themselves be immutable; the generic
reader does not deep-freeze arbitrary user objects.

D1 implements the artifact, extent, action point and builder contracts below.
`MaterializedRound` is implemented in D2. Other future sketches are not importable APIs. Future shared
protocols go into `dataset_support/base.py`; concrete readers/cache strategies
each get their own module. Avoid a second storage API: artifacts carry an engine
reader and materializers receive an engine writer only during construction.

```python
from collections.abc import Hashable
from dataclasses import dataclass
from typing import Protocol

from game_engine.contracts.history.base import HistoryReader
from game_engine.domain.boundaries import RoundBoundary
from game_engine.domain.transitions import Transition


@dataclass(frozen=True, slots=True)
class HistoryExtent:
    record_count: int
    max_consumer_lookback: int
    source_predecessors: int


@dataclass(frozen=True, slots=True)
class DatasetArtifact[RecordT, ProvenanceT]:
    history: HistoryReader[RecordT]
    extent: HistoryExtent
    provenance: ProvenanceT


class DatasetBuilder[RecordT, ProvenanceT](Protocol):
    def build(self) -> DatasetArtifact[RecordT, ProvenanceT]: ...


@dataclass(frozen=True, slots=True)
class ActionPoint[ActionT: Hashable]:
    ordinal: int
    action: ActionT


@dataclass(frozen=True, slots=True)
class MaterializedRound[ObservationT, ActionT]:
    transition: Transition[ObservationT, ActionT]
    boundary: RoundBoundary
```

Concrete builders retain `ActionT` and the concrete provenance type. For example,
`SeededRandomActionsBuilder[ActionT]` specializes
`DatasetBuilder[ActionPoint[ActionT], RandomProvenance]`; the matrix trajectory
builder specializes `DatasetBuilder[MaterializedRound[MatrixObservation[ActionT],
ActionT], TrajectoryProvenance]`. Typed constructor inputs preserve the same action
type across catalogue, policy factories, environment and output. Do not use
`dict[str, object]`/`Any` to erase these relationships. No shared universal
environment builder is justified by these four providers.

`HistoryExtent` is finite and validated: all counts are strict nonnegative ints,
`max_consumer_lookback == record_count` for these complete retained artifacts;
`source_predecessors` counts extra input records needed for transformation
(market deltas require one). It does not change `tail()` into a strict-length
query. A consumer requiring exactly H records checks availability explicitly;
the existing finite-history encoder instead permits startup prefixes. Requested
output count, actual retained count, transformation lookback and policy memory H
are distinct. The stored extent is an upper bound on reader availability, not
permission to build a policy window across a reset or partition boundary.
No provider claims an infinite history. Empty random/fixed artifacts
are valid; materialization/training additionally require a usable segment.

Each provider owns its Pydantic Settings model with a literal provider identity,
strict counts and concrete fields; each owns its builder. The generic build
protocol does not require all providers to have seed, ticker or opponent fields.
Settings compose cache/source strategies; select named implementations rather
than a single provider branching on a mode string. Any later CLI uses `CliApp`
from Pydantic Settings. Do not add a CLI in the support package.

Untrusted cached records require schema validation before constructing dataclasses.
Use distinct provenance models such as `RandomProvenance`, `FixedProvenance`,
`TrajectoryProvenance`, `StockProvenance`; all share only demonstrated identity
fields. A generic artifact keeps that concrete provenance type. Wire schemas use
versioned tagged unions, not untyped payloads or arbitrary pickles.

Before publishing **or loading** a complete joint-history artifact, validate its
cross-record semantics as well as its wire schema:

- Session/segment identities and `(session, round_number)` decisions are unique.
  Each segment follows its declared start round and contiguous increasing decision
  order; no omitted, duplicate or silently reordered committed round is accepted.
- Each player's next `before` matches its previous `after`, and both permitted
  views describe the same committed game state. The first observation matches
  the declared reset/initial recipe. Crossing sessions requires an explicit reset
  boundary; no context or pending action is silently carried across it.
- Catalogue identities/order, exact specification/rules/tolerance and player
  perspectives remain compatible with the manifest. Both committed actions belong
  to that catalogue; decision identities agree with the observation/state record
  schema. Rewards are finite and match the declared payoff convention/rules when
  those are reproducibly checkable. Generic schemas alone cannot certify a
  third-party reward model; an unsupported checker is an explicit limitation.
- `boundary` agrees with `transition.ending` and declared collection limits:
  true termination implies `Terminated`, a continuing cutoff is
  `RoundLimitReached`, and only an interior continuing record is `Continuing`.
  A segment has no successor after its terminal/cutoff record. An incomplete final
  segment must be rejected as complete, or published under a separate explicitly
  partial schema that learning consumers do not accept by default.

Validation belongs to the typed materializer/loader and its declared game/schema
validator, not to generic `FrozenHistory`: that reader cannot infer semantics of
an arbitrary `RecordT`. Test corrupted fields and inter-record discontinuities
before allowing a history to become encoded learning samples.

## Provider initialization and action identity

| Provider | Required initialization | Meaning of output | Reproducibility boundary |
|---|---|---|---|
| Seeded random | Ordered typed catalogue, finite count, required seed, RNG/sequence schema | Uniform one-sided domain actions | Local RNG; pin runtime/algorithm versions and cache exact sequence |
| Fixed | Ordered typed catalogue, finite count, compatible choice | Repeated one-sided domain action | Deterministic, no seed field |
| Policy trajectories | Specification/rules, reset recipe, segment limits, both policy factories/configurations, seed plan | Complete joint transitions plus boundaries | Reconstructible policy/private state and driver versions required |
| Stock closes | Instrument identity, date range, close basis, typed band classifier, band-to-choice mapping, catalogue, price source and cache strategy | One-sided exogenous actions with timing/source and category alignment | Immutable raw snapshot, classifier/mapping and transform versions; no generative seed |

Domain action identity is not its catalogue index. `ChoiceId(7)` need not occupy
index 7; nonnumeric enum identities also work. Serialize catalogue identity and
ordered actions using a declared versioned codec, never `repr()`, process hash,
or an accidental enum integer value. Loading rejects reordered catalogues and
unsupported action codecs. Mapping from catalogue position to tensor index
belongs to the existing integrations. Game rewards depend on the exact matrix,
tolerance and player payoff convention, not the catalogue name alone.

Random/fixed series need a compatible finite catalogue, not one particular
environment. The first trajectory provider explicitly targets matrix observations
and engine feedback policies. The stock mapper accepts a declared finite category
set and typed mapping to the supplied catalogue. Three categories and five
categories are both valid constructions; no reusable provider imports the
application's choice enum or rejects a catalogue solely because it has a different
size. An incompatible classifier/mapping/catalogue combination is rejected before
generation. The rock-paper-scissors specialization owns its concrete choice
binding and imports the game definition from its application, following the
`game-cli` refactor. Category-to-choice assignments do not have universal economic
meaning. The general provider retains its declared price/matrix-game scope.

Policy factories must create independent instances per declared reset policy.
Two supplied policies may share a class, but must not accidentally share mutable
state. Adaptive trajectory generation is deferred until snapshots, retained
learned state, exploration counters, feedback ownership and update timing are
declared. Two opaque policy instances or seeds alone cannot reconstruct it.

## Tabular learning and replay limitations

The current SARSA/Q-learning backends are **online**: preparation binds an action
to a decision/state and learning validates that committed action. A dataset reader
is not permission to call `learn` on arbitrary logged samples. An offline importer
or replay learner is a separate reviewed capability, including algorithm support
and compatibility tests; it must not bypass current prepared-action checks.

| Use | Required evidence and allowed path |
|---|---|
| Exogenous series as an opponent | A sole live collector selects the learner's action, consumes the next opponent choice causally, commits once and delivers actual samples. This generates new experience; it does not replay old learner actions. |
| SARSA trajectory training | Actions and successor actions must be generated by the evolving target behavior policy, preserving the backend's exact prepared-action handoff. A frozen historical behavior trace is not automatically on-policy for the current learner. |
| Offline SARSA research | Logged next behavior actions, behavior identity/distribution and a separately supported evaluator/correction method are needed. Do not label replay on-policy or feed a logged action where stock skrl resamples a different bootstrap action. |
| Q-learning replay | The target is off-policy, but arbitrary logged data still needs a supported update adapter, compatible state/action/reward semantics and adequate coverage. Opponent drift/partial observation can violate stationary Markov assumptions; do not claim convergence from a finite history window. |
| Supervised next-action prediction | One-sided labels may be sufficient for a declared causal prediction task. They are insufficient for reward learning. Use chronological label/feature alignment and report this different objective. |

Complete learning records require: segment/session and decision identity, player
perspective, before observation or recoverable encoded state, chosen own action,
opponent action for joint-history encoding, genuine reward with payoff convention,
real next observation/state, factual boundary, game/encoder/catalogue versions,
initial-context/reset recipe, and behavior-policy provenance. SARSA replay also
needs the actual successor behavior action for nonterminal steps, including a
declared cutoff treatment. `LearningSample` already supplies decision, state,
action, reward, next_state and boundary; it deliberately does not store a logged
next action. Do not silently add one to its schema or reinterpret it.

Engine `Transition.ending` has only `Continuing | Terminated`; the driver's
`RoundBoundary` additionally records `RoundLimitReached`. Preserve both in
`MaterializedRound`. At a round limit or selected dataset slice end, a continuing
task bootstraps from the actual final observation with configured gamma and then
resets segment context. Do not replace it with the next reset observation or mark
it terminated. True termination takes precedence and suppresses bootstrap.
End-of-file alone is not proof of environment termination. Slicing creates a
derived boundary/partition manifest without changing the source transition's
ending. A missing next observation or unsupported SARSA successor treatment is
an explicit unusable-sample error, not a zero reward or terminal row.

Exactly one owner performs each update: the policy's required feedback path or
an explicitly assembled collector delivery to that same policy-owned backend.
Dataset generation/replay must not also update through an observer. Deduplicate
delivery by run/segment/decision identity within that consumer's run; intentional
new offline epochs need declared separate semantics. Unknown partial mutation
quarantines the learner; do not auto-retry a sample. Providers cache data, not
live policies or mutable optimizer state.

## Chronological partitions and future leakage

Partition the immutable source chronology before fitting any transform, selecting
hyperparameters or generating labels with future targets. Record disjoint train,
validation and test intervals/segment IDs, source digest and partition schema.
For generated series use disjoint declared seeds/segments as appropriate; don't
pretend random shuffling protects a time-dependent market evaluation. Never split
one decision across partitions or let future samples enter an observation.

Each feature at t uses only completed records available before the decision;
current joint choices become feedback after commitment. A market delta ending at
close t is available only after that close is published. It cannot be exposed as
a pre-close feature at t. If replaying it as a hidden opponent action, reveal it
only after both choices commit. An entire reader is privileged driver data and
must not be handed to the competing policy.

Recommended first evaluation: reset context and use disjoint complete generated
segments. For market series, select a named partition context strategy:
`ColdStartContext` starts empty; a later `PriorOnlyContext` may use the immediately
preceding H completed records as read-only context, never as evaluation updates.
The latter requires aligned initial environment/encoder state and is deferred.
Do not silently warm policies from history while resetting the engine to empty.
Purging overlapping supervised windows/labels may require a task-specific gap;
H alone is not automatically the sufficient embargo. Document every sample's
feature/target span. Fit normalization/threshold tuning on training only; freeze
it for evaluation. Held-out labels never tune deadband or mapping.

## Stock close series

The selected first market adapter reuses `yfinance` in its own
`yahoo-finance-prices` distribution under `packages/datasets/`. Its library and
DataFrame dependencies are installed only when that loader is selected. The
reusable stock transform consumes a typed price-source contract and imports no
market client. Tests inject fixture responses; imports and ordinary tests do not
perform downloads. Local immutable sources remain useful for deterministic tests.
Set raw/adjusted behavior explicitly rather than relying on library defaults;
validate schemas and empty/error responses before returning typed daily closes.
See the [official yfinance history interface](https://ranaroussi.github.io/yfinance/reference/yfinance.price_history.html)
and [release/package metadata](https://pypi.org/project/yfinance/).

Proposed domain records use `date` for exchange session date, aware `datetime`
for publication/availability, `Decimal` for close/deadband arithmetic, nominal
instrument identity (source symbol, exchange, currency, stable identifier where
available), and enum close basis. `ClosingAction[BandT, ActionT]` retains previous/current
session dates, effective availability, ordinal, computed percentage, classified
band and mapped domain action; provenance binds the source prices. An action-only projection is
explicit and retains its parent digest/alignment.

For adjacent accepted closes P_prev and P_current:

`delta_pct = 100 * (P_current - P_prev) / P_prev`

The denominator is the preceding close. A three-band recipe uses finite
nonnegative deadband d in **percentage points**, so d=0.1 means 0.1%, not 10%.
Rise iff delta_pct > d; fall iff delta_pct < -d; flat iff -d <= delta_pct <= d.
At d=0, exact equality is flat. This is one classifier recipe, not a fixed choice
count in the stock provider. Specify decimal precision/rounding in the transform
schema and classify the unrounded computed delta, not a display-rounded value. N actions require
N+1 usable closes including the extra preceding trading session. To provide H
earlier mapped actions as context as well as N outputs requires N+H+1 closes.
Do not substitute calendar-day subtraction for predecessor-session lookup.

### Classification and choice mapping

Keep three explicit stages: valid prices to percentage change, percentage change
to a declared category, and category to the target game's action. The first two
are reusable source-domain operations; the application selects/configures them
and supplies its choice mapping. Keep the reusable classifier and mapping
contracts in `stock_close_actions/base.py` until actual other consumers justify
extracting another shared library. They are transformation strategies, not extra
dataset providers or a second storage API.

Proposed generic contracts (design sketches only):

```python
from collections.abc import Hashable
from decimal import Decimal
from typing import Protocol


class DeltaClassifier[BandT: Hashable](Protocol):
    @property
    def categories(self) -> tuple[BandT, ...]: ...

    def classify(self, delta_pct: Decimal, /) -> BandT: ...


class ChoiceMapping[BandT: Hashable, ActionT: Hashable](Protocol):
    def map_choice(self, category: BandT, /) -> ActionT: ...
```

`StockCloseActionsBuilder[BandT, ActionT]` composes a `DeltaClassifier[BandT]`,
`ChoiceMapping[BandT, ActionT]` and `ChoiceCatalogue[ActionT]`; its output retains
both type parameters in `ClosingAction[BandT, ActionT]`. Use enum or Literal
category identities, never unvalidated category strings. The rock-paper-scissors
builder specializes these contracts to its concrete category and action types.
Use named Pydantic settings recipes such as `ThreeBandThresholds` and
`FiveBandThresholds` that construct strategies; avoid an algorithm branching on a
choice-count flag. Each concrete classifier/mapping implementation has its own
focused module. No thresholds or action assignments are inferred from action names
or catalogue indices.

For example, a five-band symmetric recipe uses finite h > d >= 0:

| Percentage change x | Category |
|---|---|
| x < -h | Very low |
| -h <= x < -d | Low |
| -d <= x <= d | Same |
| d < x <= h | High |
| h < x | Very high |

The game supplies the five concrete actions these categories map to. Another
three-choice game can reuse three-band classification with a different exhaustive
mapping. Other finite counts use explicitly configured valid intervals/categories;
they do not require changing price loading or percentage calculation. Validate
strict threshold ordering, finite values, exact endpoint inclusivity, complete
real-line coverage with no gaps/overlaps and exactly one category per valid delta.
At d=0 the middle band still contains zero. Boundaries +/-h belong to Low/High in
this five-band recipe; alternative conventions require a named/versioned recipe.

Validate mapping exhaustiveness over the classifier's categories and membership
in the target catalogue before producing records. For the initial equal-category
and choice-count use cases, use a named `BijectiveChoiceMapping` validating unique
targets and complete catalogue coverage. A later many-to-one or partial-catalogue
mapping is a distinct declared contract/strategy, not an accidental duplicate or
missing entry. Cache identity includes category schema/order, thresholds/endpoint
conventions, classifier version, target catalogue and the entire mapping. Reusing
raw price/delta caches across three/five-choice specializations is valid; reusing
their final action artifacts without matching classification/mapping identity is
invalid. Tuning thresholds on held-out prices remains future leakage.

Explicit validation and source semantics:

- **Close basis/corporate actions:** compose named `RawCloseBasis` or
  `SplitDividendAdjustedCloseBasis` settings/normalizers rather than guessing a
  vendor default. Raw series can encode split/ex-dividend jumps as actions;
  adjusted series answers a different question. Do not mix bases in one artifact.
  Retain the adjustment method/version, split/dividend events if supplied, source
  as-of time and correction history. Adjusted histories may be revised using
  later events; an as-of snapshot alone does not prove point-in-time availability
  for each historical date. Without point-in-time data, label the experiment
  retrospective and don't claim an information-available-then backtest. No return
  or tradability claim follows from these game actions.
- **Dates/calendars:** explicitly declare exchange timezone, session calendar and
  calendar version, currency and completed regular-session close convention.
  Store UTC-aware availability separately from local session date; account for
  holidays, early closes and DST. If the source lacks publication timing, require
  a declared conservative availability convention and record that assumption.
  Reject partial/current session bars. Consecutive means adjacent trading
  sessions under that calendar, including a Friday-to-Monday return.
- **Missing sessions:** default to rejecting unexpected gaps and insufficient
  predecessors; weekends/known holidays are not gaps. Do not forward-fill,
  interpolate or compress an unknown multi-session gap into a one-session delta.
  An eventual gap-tolerant transform needs a separate named schema/strategy and
  records its spans. Do not silently truncate to a shorter requested history.
- **Duplicates/order:** loader normalizes a documented source ordering to ascending
  session date and records that normalization. Mapper requires strict ascending
  unique sessions. Reject duplicate dates, including identical duplicate prices,
  conflicting corrections or out-of-order normalized inputs; never take an
  arbitrary last row. Historical corrections create a new source snapshot.
- **Numeric/schema validation:** reject nonpositive/nonfinite closes (including
  NaN/infinity), booleans, missing required fields, mixed instrument/currency/basis,
  unknown response schema and finite-arithmetic overflow. Validate both preceding
  and current prices before division. Do not interpret an error/rate-limit object
  or empty payload as an empty successful dataset.

## Reproducibility and storage ownership

Current decision: providers publish typed in-memory histories through the engine
reader/store capabilities. Persistent dataset caching belongs to later storage
strategies, including possible Postgres or PyArrow/Hugging Face implementations.
Do not build a cache/refresh framework into these provider packages. No such
backend is selected or installed now. The requirements below describe future
storage behavior, rather than current provider implementation work.


Cache immutable **data**, with separate raw-source and derived-artifact layers.
Proposed common primitives are justified only once the first two providers share
them. Keep source download logic in its loader. Use separate typed strategies
such as `PinnedCacheOnly`, `RefreshIfStale`, `ForceRefresh` and `NoCache`, injected
at construction; avoid a cache mode string inside a universal provider.

- Canonical semantic request identity includes provider/schema/implementation
  versions, serialized ordered catalogue, count/range, category schema/order,
  classifier/thresholds/endpoint conventions, full choice mapping and precision,
  game/reset/opponent identity where relevant, source schema/endpoint/instrument,
  close basis/calendar, and source snapshot digest. Policy trajectories also need
  policy package versions/settings, reconstructible initial snapshots, retention
  and update-owner semantics, driver/encoder versions as applicable.
- Random providers require an explicit seed. Derive separate named stream seeds
  for players, environment and segment from a documented master-seed derivation
  schema, never Python's salted `hash()`. Record derivation/runtime/RNG versions
  and stream identities. Do not reset all streams to the same seed each segment.
  Fixed and stock transforms have no artificial seed. Engine integrations use
  random session UUIDs today; seeded semantic equivalence does not imply identical
  serialized bytes. Either record/cache those identities as produced or review a
  deterministic session-ID recipe before promising byte-for-byte regeneration.
- Separate a request key from a content digest: key identifies intent; digest
  identifies actual validated canonical record bytes. Never use Python object
  hash/repr. A versioned canonical wire schema/action codec defines the digest;
  include record count, ordering and parent digests. Hash checking detects damage,
  not trust in an untrusted publisher. Never deserialize executable objects.
- Manifest records provider identity/version, schema, request digest, content and
  parent digests, actual extent, source range/availability/as-of/fetched-at UTC,
  causal/retrospective qualification, seed plan when applicable and dependency
  versions relevant to regeneration. Credentials and credential-bearing URLs are
  excluded from manifests/logs; include only nonsecret entitlement/source identity
  if it changes content. Keep configuration secrets in loader-owned settings.
- Build in a temporary entry on the same filesystem, validate count/schema/hash,
  then atomically publish manifest plus payload. A failed/partial build is not a
  cache hit. Shared cache access requires per-key lock/atomic winner semantics;
  concurrent builders cannot replace a published digest in place. Bound sizes
  before allocating; path keys must be validated digests below the configured
  cache root. Corrupt/unknown-schema entries fail explicitly, not silently load.
- `PinnedCacheOnly` requires an exact available digest and never accesses network;
  absence/corruption fails. For discovery requests, freshness is determined from
  declared source publication/calendar rules and an injected clock. `RefreshIfStale`
  fetches only on an explicit build and creates a new immutable snapshot. Offline
  stale reuse needs an explicitly selected stale-cache strategy and records that
  fact; do not silently substitute it. Tests inject time/fixtures.
- A future network loader uses explicit timeouts, bounded retries/backoff, honors
  rate-limit/retry metadata and has a configured request budget. Authentication,
  schema and semantic errors fail without retry; retryable transport failures
  never turn into fabricated price rows. No downloads at import or in tests.

For a generic in-memory action type without a stable codec, generation/read use
can remain valid, but portable caching is unavailable until a codec is injected.
Do not claim arbitrary hashable objects can be persisted reproducibly. A seed is
also insufficient when policies rely on global RNG or unrecorded private state;
reject a reproducible-cache claim for that configuration.

## Folder scaffold and staged delivery

This is the current review scaffold for reusable providers. The mirrored target
game-specialization layout is defined above and will be created by the application
integration owner. No application-specific files are written in this scoped change.

```text
packages/dataset-support/                # shared mechanics outside provider group
  README.md
  src/dataset_support/
    __init__.py
    frozen_history.py                   # implements existing HistoryReader
    py.typed
  tests/test_frozen_history.py
packages/datasets/                       # current grouping only, no __init__.py
  README.md
  seeded-random-actions/README.md        # own future settings/builder/provider/tests
  fixed-actions/README.md                # own future settings/builder/provider/tests
  policy-trajectories/README.md          # own future settings/builder/materializer/tests
  stock-close-actions/README.md          # own future settings/builder/prices/mapping/tests
  <future-source>-prices/                # only after source review; independent loader
```

No unregistered `pyproject.toml` or empty raising provider implementation is added.
When a concrete package begins, add its manifest, `src/<import_name>/`, typing
marker, focused `tests/`, README/API, uv workspace registration and quality paths
together. Do not enable a broad workspace glob containing placeholder directories.

| Stage | Implementation and tests | Exit gate |
|---|---|---|
| D0, this change | Proposal, ownership READMEs, immutable reader; compare reader ordering/tail/strict limits with engine store; reject mutable input | Focused source checks and fresh read-only design validator, no full-provider completion claim |
| D1 | Approve contracts; register support and independent random/fixed packages with mirrored game settings/builders; exact extents, nominal action codecs, seed streams | Zero/invalid/large bounded counts, different game catalogues and concrete specialization typing, unknown fixed action, seed/prefix/interleaving/global-RNG tests; generic positive/negative type fixtures; isolated builds/imports |
| Later storage | Persistent cache/provenance backend, separately reviewed after providers | Key-change matrix, canonical bytes, unknown schemas, corruption/count mismatch, interrupted writes, concurrent builds, path containment, fake clock and offline miss/stale rules; no network |
| D2 | Matrix policy trajectory materializer, reconstructible nonadaptive/frozen policies first | Both perspectives, direct-runtime equivalence, independent policy instances, exactly one step/update, true ending/cutoff precedence, cancellation/commit failure, cross-record semantic corruption rejection, cache hit does not run policies, deterministic semantic replay |
| D3 | Reusable stock pipeline, typed classifiers/mappers, independently packaged yfinance loader and mirrored RPS specialization | Three/five-band thresholds and exact endpoints, invalid/overlapping/missing intervals, category/action mapping coverage/bijection, cross-game generic type failures, classifier/mapping cache isolation, Decimal precision, denominator, N+1/N+H+1 rows, basis identity, calendars/availability, gaps/duplicates/order and malformed prices |
| D4 | Approved application consumption, chronological plans and explicitly supported replay algorithms | Leakage windows/labels, frozen evaluation, prepared-action identity, genuine final observation/cutoff bootstrap, single-update ownership; offline capability rejection until supported |

After D0, each implemented stage runs the configured Ruff formatting/lint, strict
ty, Bandit, Radon/Xenon (B absolute/modules, A average), focused pytest/branch
coverage, lock validation and affected wheel/sdist builds through uv. Integrating
owners add source/test paths and Windows/Linux checks; Hadolint applies when a
Dockerfile exists. Run a fresh read-only validator before proceeding and resolve
its findings. D0's direct-source checks do not constitute application quality
gates or packaging/CI evidence.

## Proposed integration for the training/root owner

This change intentionally does not edit root configuration, engine, integrations,
policies or `policy-training`. The training branch has separate uncommitted work.
The following edits are proposals for that owner after review:

1. Add an architecture responsibility/dependency row for independent datasets and
   a link to this proposal; keep engine dependencies unchanged. Preserve the
   one-driver and policy-owned update rules in all diagrams.
2. Apply the mirrored layout above: reusable provider libraries under
   `packages/datasets/`, their named concrete specializations under
   `apps/rock-paper-scissors/datasets/`. Keep the reusable CLI named `game-cli`.
   Source-domain knowledge stays in reusable providers; concrete actions,
   classification/mapping selection and defaults stay in application assembly.
   Preserve the generic category/action relationships through all layers. Register only
   implemented dataset projects as explicit uv workspace members,
   sources and appropriate development dependencies. Add per-package manifests
   and lock updates together. Configuration extras can depend on Pydantic
   Settings; inference/support imports stay framework-free. Put download clients
   only in their selected concrete loader distribution and keep them optional.
3. Add registered source/tests to Ruff, strict ty paths, pytest discovery/coverage,
   Bandit, Radon/Xenon and pre-commit/CI paths. Do not run all-file mutating tools
   over another owner's work. Ensure isolated package builds do not require the
   grouping directory to be a distribution.
4. Add a training-owned series-opponent actor only when its typed capability is
   agreed: an action reader plus cursor/availability/boundary plan, explicit
   exhaustion, independent evaluation cursor, checkpointed source digest/cursor
   and reconstructible reset. It supplies opponent actions; the existing
   collector still owns environment advancement and learner delivery. No dataset
   hook should call `reset`/`step` on that collector's environment itself.
5. Keep online collection, pure history analysis and offline replay as separate
   assembled consumers. Reject unsupported historical learning at startup. Do
   not expose a generic `dataset -> learner.learn()` shortcut. Inference exports
   remain distinct from dataset caches and resumable experiment checkpoints.

Review decisions still needed: exact action codec/wire schema; retained history
size limits; which context initialization capability is worth adding; policy
factory/reset/snapshot identity; whether adaptive trajectory generation is needed;
whether offline Q-learning/SARSA is in scope and supported by the selected backend;
stock source/entitlement, close basis, instrument/calendar/availability conventions,
concrete threshold recipes/choice mappings and freshness policy. Recommendations above allow useful
random/fixed and local-fixture work without silently deciding those questions.

## Current implementation tracking

- Application separation and committed D0 design/scaffold: #46.
- Dataset roadmap: #47.
- D1 support plus fixed/random providers and game specializations: #48.
- D2 policy trajectories: #49.
- D3 stock transformation and isolated yfinance loader: #50.
- D4 causal training consumption and chronological partitions: #51.

Shared support is `packages/dataset-support`; `packages/datasets` contains only
independent provider/loader projects. Persistent caching and storage backends are
later work. Existing online learner contracts remain intact; unsupported offline
SARSA/Q replay is rejected explicitly rather than silently enabled.

## D2 implementation decisions

The [trajectory provider](../packages/datasets/policy-trajectories/README.md)
uses the existing engine SessionPlan as its sole materialization driver. Its
combined managed-policy contract makes feedback and cleanup explicit, rejects
shared owner identities in constant time and retains partial progress in typed
failures. Completed output is validated by matrix replay before publication.
Factory/configuration and Python/engine/provider versions qualify reproducibility;
new session UUIDs are retained as produced. The standard matrix never terminates,
so an N-round segment ends in a factual collection cutoff. No arbitrary terminating
environment, adaptive snapshot generator, portable cache or offline optimizer is
claimed. The RPS specialization composes fixed/random and deterministic history
settings; it contains no separate transition or update logic.

## D3 implementation decisions

The stock provider retains BandT/ActionT through injected classifiers, mappings,
builders, records and provenance. Three/five/arbitrary ordered finite bands share
one pinned Decimal transform. Thresholds and mappings remain required inputs.
The independently selected Yahoo loader owns yfinance/exchange-calendars, returned
symbol validation, daily schema normalization and assumed calendar availability.
Exact ranges/counts/basis are explicit. No automatic repair, sorting, deduplication
or partial publication occurs. Imports/tests never download. Snapshot provenance
retains exact prices and retrospective qualification; persistent caching stays
with later storage backends. See the provider and loader READMEs for public APIs.

## D4 implementation and policy ownership

Training-owned action snapshots/cursors now consume the engine reader through the
existing collector, with chronological cold-start partitions, safe boundary resume
and held-out evaluation. Raw historical Q/SARSA replay remains unsupported. See
[dataset training](dataset-training.md). Concrete training configuration and entry
points live alongside RPS policy instances under apps/rock-paper-scissors/policies,
with shared schemas in policy-support and a lightweight game-definition package.
The game CLI owns no training module. Dataset bindings import rps_game_definition
directly, so they no longer depend on the CLI app. See
[policy training ownership](policy-training-ownership.md).
