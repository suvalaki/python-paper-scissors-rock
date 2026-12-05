# Policy and training architecture

A policy should work in a human match, a training experiment or frozen evaluation with the same meaning for an observation, a choice and a reward. The package boundaries keep game rules, policy state and experiment state independently owned.

## Ownership from a decision to a saved policy

A round must produce one reward and one required delivery per actor. Keeping the owners explicit also lets the base game load a frozen policy without installing the training stack.

<div align="center">

| Boundary | Owner and reason |
|---|---|
| Game and observation | The engine commits the joint action and computes rewards. A policy sees permitted observations and completed feedback. |
| Reusable decision strategy | Each concrete policy owns its builder and settings. Policy support supplies shared private memory, encoding and table validation. |
| Framework adapters | PettingZoo and the skrl environment wrapper carry actions and observations. The skrl policy backend owns the learner update and its RNG. |
| Dataset input | A provider exposes a typed history. The trainer snapshots a one-sided opponent sequence and advances its cursor after commitment. [Dataset architecture](datasets-architecture.md) covers provenance, projection and chronological partitions. |
| Experiment | The generic trainer owns collection, schedules, evaluation and checkpoints. Game-specific configuration belongs to the RPS policy binding. |
| Play | The app resolves a policy recipe and injects its decision and feedback capabilities. Frozen inference consumes a portable table. |

</div>

## Game-specific training entry points

Keeping the training command beside its policy gives each algorithm an explicit configuration and resume boundary. The SARSA and Q-learning commands validate checkpoint ownership before updating or writing. Both delegate collection and restoration to the same generic trainer. Shared RPS schemas live in rps-policy-support. Dataset bindings and policy settings share the lightweight RPS game definition.

The named commands are `rps-sarsa-train` and `rps-q-learning-train`. The Q-learning binding also supplies the legacy mixed-learner aliases, including `matrix-train`. The base app can install training through an extra. For a worked run from training through export, frozen play and resume, see the [training walkthrough](../packages/policy-support/docs/training-walkthrough.md).

## In-process policies

Simple opponents give us predictable cases for checking a new strategy. Running them as ordinary Python objects keeps a fixed or random opponent cheap to construct and easy to exercise with a scripted sequence of moves.

The [independent policy libraries](../packages/policies/README.md) add reactive rules,
empirical frequency responses, conditional responses, and bounded joint-context
matching. Their generic matrix-specific builder preserves the combined decision
and feedback capability through shared primitives in `packages/policy-support`.
Every reusable algorithm has its own project, source, builder, settings, and tests directly
under `packages/policies`. The CLI explicitly registers each receiver at assembly;
no concrete policy dependency or learning code is added to the engine. A literal
settings discriminator preserves opponent identity across command serialization.
These existing rule policies remain standard-library-only, with optional Pydantic Settings
configuration. The catalogue specifies cold starts, tie-breaking, memory bounds,
player-relative payoffs, and the later progression to finite-state value methods
and approximators.

The first policy libraries implement random selection and fixed selection. They
use direct typed calls. A fixed policy validates catalogue compatibility during
assembly. A random policy consumes the declared choices and an injected random
generator rather than assuming a particular catalogue size.

History-aware rule policies reuse policy-support in addition to the engine and standard library.
Validated configuration is an optional `settings` extra in each policy package.
Those models use Pydantic Settings with policy-specific environment prefixes and
delegate construction to their own builders. The CLI specializes their action
parameters for its supplied game, while other applications can use other action
types without importing terminal code.

A policy's decision interface remains independent of its model framework. An
adaptive policy separately receives permitted feedback. It owns its update
algorithm, buffers, update schedule, and parameter publication. The engine
publishes game lifecycle events and does not call an optimizer.

Learning can occur during gameplay without moving learning code into the game
runtime. An in-process adaptive policy or its external host can own a reusable
learning component. A standalone trainer can reuse that component.

## PettingZoo-to-skrl integration

We chose PettingZoo's Parallel API because one step accepts both players' actions together and returns each player's observation, reward and ending flags. That matches the engine's simultaneous round. skrl already wraps this API for Torch, so we can reuse its tensor conversion and its tabular learners while keeping both frameworks outside the engine. PettingZoo supplies the environment interface. SARSA and Q-learning supply the policies.

The selected learner is **skrl with its PyTorch backend**, using its tabular
`SARSA` and `Q_LEARNING` agents. The environment path is:

<div align="center">

```mermaid
flowchart LR
    Collector["One collection driver"] --> Binding["game-skrl typed bindings"]
    Binding --> Stock["skrl PettingZooWrapper"]
    Stock --> Parallel["game-pettingzoo Parallel environment"]
    Parallel --> Core["Core matrix environment"]
    Collector --> Agents["One learner backend per player"]
    Agents --> Tables["Finite Q-tables"]
```

</div>

`packages/integrations/game-pettingzoo` translates our environment into standard
PettingZoo Parallel reset/step results. `packages/integrations/game-skrl` constructs the
existing `skrl.envs.wrappers.torch.wrap_env(..., wrapper="pettingzoo")` and binds
its results to our typed per-player collection contracts. Reuse that stock
wrapper; do not create another tensor-conversion implementation. These two
adapters are separate from policy-owned value updates. They are now implemented;
see the [Parallel API contract](../packages/integrations/game-pettingzoo/README.md) and
[typed collection contract](../packages/integrations/game-skrl/README.md).

`SkrlCollection` returns immutable nominal states and completed learning samples.
It validates CPU tensor shapes/dtypes, signed int32 IDs, finite float32 rewards,
both player mappings and factual boundary flags before publishing a sample. Stock
reward rounding is verified, while domain samples retain original core rewards.
`RequestedReset` adapts public reset calls so every requested seed reaches the
environment without private-field or global-RNG mutation. A collection claims its
target once; immutable snapshot checks detect external core/adapter mutation.
Uncertain reset/step/state failures quarantine the collection until explicit reset,
retaining committed progress without automatic replay.

The optional `learning` development group pins the released CPU stack through uv.
Quality hooks and Windows/Linux CI explicitly select it, exercising integration
tests without silent skips. The engine and base gameplay CLI run independently of both integrations. The learner adapters live in skrl-policy-support.

The bridge exposes stable `observation_spaces` and `action_spaces` mappings as
well as the corresponding methods, and supplies the state surface required by
the stock wrapper. Each actor receives its own encoded observation. Any global
`state()` contains only completed public data and is not substituted for the
actor's observation. Validate state/action indices, single-environment batch
shape, integer observation dtype, reward dtype, player mapping and final views
at the library boundary; third-party `Any` does not escape into our contracts.

One driver owns each environment instance. Collection submits both choices from
the same completed snapshot, steps once, then delivers the resulting transition
to each player's backend. Interactive gameplay uses the existing match runtime
and required policy feedback instead; it does not run the collector concurrently.
Using the environment wrapper does not automatically wire two independent
single-agent SARSA/Q learners into a multi-agent trainer. The tabular training
application explicitly composes those per-player backends.

skrl is the current integration target. TorchRL, RLlib and MushroomRL are not
implementation targets in this plan. PettingZoo remains a standard interface
available for later integrations.

[skrl Parallel wrapper](https://skrl.readthedocs.io/en/latest/api/envs/multi_agents_wrapping.html),
[tabular SARSA](https://skrl.readthedocs.io/en/latest/api/agents/sarsa.html),
[tabular Q-learning](https://skrl.readthedocs.io/en/latest/api/agents/q_learning.html).

## Finite-history value policies

A table needs a finite set of keys, but a match can keep going and its complete history keeps growing. A bounded window of revealed moves gives the learner a repeatable context whose storage cost we can calculate before training.

A policy's state is the last H **completed joint moves**, ordered as (own,
opponent), with distinct encodings for startup histories shorter than H. The
declared nonterminal context count is `S = sum(C ** (2*h), h=0..H)` for C choices.
Three choices and H=2 give 91 context states and 273 state/action values. A backend
that indexes a terminal observation additionally reserves and budgets a zero
terminal row. H=0 is a valid one-state, memoryless representation.

The encoder enumerates a finite declared domain. Compute state/table cardinality
and storage bounds before allocation; reject unsupported sizes without attempting
a huge allocation. Session UUIDs, absolute round numbers, unrestricted scores and
opponent-private memory are not table keys. A full table covers the chosen
representation, not every possible hidden opponent state. Validate against fixed
and matched-memory opponents first; longer-memory or adaptive opponents require
empirical evaluation rather than a generic convergence claim.

The selected objective is **continuing discounted reward**, with `0 <= gamma < 1`.
Round limits are collection cutoffs, not task terminals. H limits remembered
history, not the future reward horizon. Remaining rounds are not an encoder
feature. A finite N-round return objective would be a separate design, including
remaining time in the observation/state.

<div align="center">

| Boundary | Learning treatment |
|---|---|
| Continuing completed round | One update from its real next observation |
| True environment termination | Reward-only target; no future-value bootstrap |
| Round-budget cutoff | Bootstrap from the actual final observation, then reset segment context |
| Cancellation before another commitment | No synthetic transition or extra reward/update |
| Failure or missing feedback | Retain confirmed progress; invalidate uncertain learner state and require explicit reset/restore before reuse |

</div>

If a true environment ending coincides with a collection limit, termination
dominates the bootstrap decision.

`RoundCompleted.boundary` carries `Continuing`, `Terminated` or `RoundLimitReached`.
The runtime classifies this fact from the committed environment ending and its
own round budget before required delivery. It leaves the stored environment
ending unchanged: a collection cutoff does not terminate the environment.
The policy/collector maps these facts to learning treatment; the engine does not
select discounts or perform updates. Finalization must not cause an already
delivered transition to be learned twice, and a reset observation must never
replace the final observation. A valid committed transition that was never
delivered cannot be reconstructed from a session-finish count.

skrl's current implementation bootstraps on truncation and suppresses that term
on true termination. Check the pinned implementation with numerical tests, as
documentation and release behavior can differ.
[Termination and truncation](https://gymnasium.farama.org/tutorials/gymnasium_basics/handling_time_limits/).

### Learner and action contracts

For SARSA, the next action used in an update must be the action the player actually takes. Carrying that prepared decision across the update boundary keeps exploration consistent even if the runtime asks for the choice twice.

The framework-free foundation in `policy_support.tabular` declares generic
`StateEncoder`, `LearnerBackend`, `PreparedDecision`, and snapshot/restore
contracts. `JointHistoryEncoder` implements pure encoding and rolling advance;
`HistorySpace` bounds states, entries and numeric payload bytes before allocation,
including an optional reserved terminal row. `TableMetadata` preserves exact
compatibility identity. The contracts preserve relationships between domain
action, catalogue index, encoded state and feedback throughout.
The numeric boundary validates finite rewards, table values and conversion to the
selected dtype; the scalar engine accepting a finite number does not imply that
float32 can represent it. Reject unsupported magnitudes or use an explicitly
configured normalization strategy, while reporting original game rewards.

`packages/skrl-policy-support` owns common backend adaptation, not concrete
policies. The implemented [backend contract](../packages/skrl-policy-support/README.md)
uses public skrl model/agent calls to construct tables, record transitions
and update. Do not copy update kernels or mutate private library fields.
`sarsa-policy` and `q-learning-policy` each own their settings, builder, concrete
policy and dedicated tests, with the same layout as the existing policy projects.

The [SARSA policy package](../packages/policies/sarsa-policy/README.md) now composes
these contracts. Framework-free shared lifecycle types distinguish idle, ready,
chosen, ended and faulted states. Settings/builders remain policy-owned; a generic
feedback-settings base lets the CLI register the combined capability explicitly.
Frozen evaluation uses immutable canonical table data without importing a learner.

<div align="center">

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Ready: SessionStarted
    Idle --> Faulted: Uncertain initialization
    Ready --> Chosen: choose
    Chosen --> Chosen: Repeat same observation
    Chosen --> Ready: Continuing feedback
    Chosen --> Ended: Terminal or cutoff feedback
    Ready --> Idle: Confirmed cancellation
    Chosen --> Idle: Confirmed cancellation
    Ended --> Idle: SessionFinished
    Ready --> Faulted: Missing committed feedback
    Chosen --> Faulted: Uncertain update or missing feedback
    Faulted --> Idle: Explicit reset or restore
```

</div>

The SARSA update samples a next action inside the library's policy call. Capture
that prepared action and return **the same action** at the next decision. Calling
the stock action method again can resample and break trajectory SARSA semantics.
A model/action handoff adapter must establish this property without replacing
the library's update formula. Q-learning uses the maximum next-state value and
prepares its next behavior action after the update. Repeated choose requests
return the prepared action without consuming RNG or applying another update.

<div align="center">

```mermaid
sequenceDiagram
    autonumber
    participant Driver as Runtime or collector
    participant Policy as Policy adapter
    participant Encoder as History encoder
    participant Backend as skrl backend
    participant Library as skrl agent
    participant Handoff as Table and action handoff
    Driver->>Policy: Start segment
    Policy->>Encoder: Reset bounded context
    Policy->>Backend: Prepare initial decision
    Backend-->>Policy: Cached action for decision identity
    loop Each committed interaction
        Driver->>Policy: Choose from completed observation
        Policy-->>Driver: Return prepared action
        Driver->>Driver: Collect opponent and commit joint transition
        Driver->>Policy: Required completed feedback with boundary facts
        Policy->>Encoder: Append revealed joint move and encode next state
        Policy->>Backend: Learn one identified transition
        Backend->>Library: Record transition and run public update lifecycle
        alt SARSA continuing or cutoff
            Library->>Handoff: Select next action while updating
            Handoff-->>Library: Selected action and table access
            Handoff-->>Backend: Preserve selected action for handoff
        else Q-learning
            Library->>Handoff: Maximum next-state value
        end
        Library->>Handoff: Apply supported tabular value update
        Library-->>Backend: Update completed
        Backend-->>Policy: Confirm update and next prepared decision where applicable
    end
    Driver->>Policy: Finish segment without replaying its last update
```

</div>

Adaptive and frozen evaluation behavior are distinct composed components rather
than a training-mode boolean in our public API. Values, visitation/schedule
counters and learner RNG persist across segments. Context, pending action and any
transient trace reset. Do not inherit the current rule-policy base's forced cold
start or reset learned tables on every session start. Frozen evaluation advances
history while keeping values immutable and choosing greedily with catalogue-order
ties. Training uses owned seeded exploration; rule policies retain their existing
deterministic semantics.

The stock tabular model uses the backend RNG. Give each learner reproducible
owned RNG context and restore ambient state around library operations so
interleaving two learners cannot change their independent streams. Start with
one environment and one sample per learner update; vectorized duplicate-index
updates require a separate correctness/performance design.

<div align="center">

```mermaid
stateDiagram-v2
    [*] --> Unbound
    Unbound --> Ready: Start context and prepare action
    Ready --> Ready: Repeated choose returns same action
    Ready --> Updating: Identified committed feedback
    Updating --> Ready: Confirm update and prepare next action
    Updating --> SegmentClosed: Terminal or cutoff update confirmed
    Ready --> SegmentClosed: Cancel without new commitment
    Updating --> Faulted: Delivery or update outcome uncertain
    Faulted --> Unbound: Explicit reset or compatible restore
    SegmentClosed --> Ready: New segment keeps values and resets context
    SegmentClosed --> [*]: Export or release
```

</div>

Required learner updates use policy feedback or the collector's typed delivery
path. Optional logging/measurement callbacks observe them and must not become
the update trigger. On an uncertain backend exception, fail the session and
quarantine that learner; automatic replay cannot promise exactly-once mutation.
Initial checkpoint resume is supported only at a completed segment boundary.
Inference exports and resumable checkpoints are different artifact types.

### Supported progression and dependency evidence

SARSA and Q-learning give us two distinct update targets we can check by hand on a small table. That makes them a practical first test of a learner backend before extending the catalogue.

The first batch implements independently packaged SARSA and Q-learning, reusing
skrl agents. Q-learning with gamma=0 supplies the immediate reward-value baseline.
Expected SARSA, tabular Double Q-learning, SARSA(lambda), Dyna-Q and Minimax-Q
remain support-gated proposals. skrl's neural DDQN is not tabular Double Q-learning.
Adding one requires verified backend support or an explicit new design; do not
silently introduce custom kernels or neural approximation to fill a gap.

The workspace pins the learning stack in the [lockfile](../uv.lock). The backend tests check ordinary, terminal and cutoff updates, RNG ownership and SARSA action handoff.

## Training, export and evaluation

To tell whether a policy learned a useful response, we need to freeze what it learned and play it on held-out inputs. We also need enough state to resume an interrupted experiment. Those uses call for different artifacts.

The separate `packages/policy-training` application owns Pydantic Settings /
`CliApp` commands, experiment assembly, one-driver collection, opponent schedules,
evaluation and artifact destinations. Online adaptation stays policy-owned and
uses the same reusable backend; the game runtime does not import the trainer.

Keep the selected adaptive behavior active during training. Evaluate a distinct
frozen component over held-out sessions/seeds, both player positions and different
catalogues/payoff magnitudes. Start with fixed and matched-memory opponents, then
use the existing deterministic catalogue; report adaptive self-play separately.
An independent uniform random opponent is a negative control, not a guaranteed
positive-reward test. Report multi-seed return distributions and contextual
visitation without fragile short-run win-rate assertions.

Artifact schemas record choice ordering, matrix identity and tolerance, player
payoff convention, history/schema version, table shape/dtype, discount/objective,
learner version and validated settings. Numeric payloads must be finite and
shape-compatible. Portable table export uses validated data, not unrestricted
pickle. A resumable segment-boundary checkpoint additionally records table update
counts, RNG and exploration/schedule state, opponent configuration and next segment
identity; context is empty at that boundary. Exact resume also requires every
persistent adaptive opponent's learned state and RNG. Initially restrict exact
resume to opponents reconstructed/reset from recorded configuration and seeds, or
checkpoint all owned persistent participants. Reject exact-resume claims for an
opaque, unrestored opponent. Mid-segment restore needs a later design covering
live environment and transient opponent state.

Use existing callback instrumentation and pyperf to attribute policy decision,
encoding, learner update, collection, startup and memory costs. No numerical
performance targets have been set; record evidence and optimize only when justified.

### Implemented training boundary

A collector must deliver exactly one update per committed round, including when both players learn. Giving one driver ownership of the environment and both deliveries makes that guarantee testable.

The [policy-training application](../packages/policy-training/README.md) composes
named reconstructed-opponent and owned-self-play plans. Its collector verifies
learner player, exact game specification and history/table shape before choosing.
It is a one-shot environment owner. Both choices use the same completed snapshot;
one stock-wrapped joint step is followed by one required delivery to each actor.
Backend actors update directly; policy actors use feedback, never both paths.
Faults quarantine all owned learners and attempt closure even if another cleanup
operation fails. A failed experiment cannot checkpoint or automatically replay.

`policy_support.artifacts` is framework-free. Inference schema v1 records full
compatibility data, parameters and producer versions with finite canonical table
values and visits. It supports declared zero/one terminal-row layouts; skrl
backends require the reserved row. Readers reject unknown/duplicate fields,
incompatible identities, excessive input size/nesting and allocation overruns.
Concrete policy packages own frozen-file settings/builders. Frozen gameplay loads
these data without importing policy-training, skrl, Torch or environment adapters.

Training checkpoints add every persistent learner's CPU RNG state, counters, full
experiment/opponent configuration and next segment index. Exact resume requires
matching trainer/producer versions. Restore builds and validates a new local
experiment before exposing it; self-play restores both learners. Reconstructed
opponents start fresh from domain-separated recorded seeds. Atomic replacement
applies per file, with the checkpoint authoritative; multiple output files are
not a transaction. Only completed healthy segment boundaries are supported.

Frozen/adaptive evaluation verifies source algorithm/parameters and metadata,
reports source producer identity and canonical table hash, and uses distinct held-out
seeds. Explicit random-opponent seed overrides and adaptive learner overrides are
rejected when they would defeat held-out streams. Player/game-specific artifacts
are trained independently. Reports separate realized returns and observed
state/action visitation from claims about convergence.

Existing callback middleware instruments decisions, action-to-tensor encoding,
joint collection including history encoding, required updates, feedback and
cleanup. Measurement requires exact expected counts, closed spans and healthy
observers. Native pyperf owns warmup/calibration/workers/results; complete fresh
experiments are measured separately with/without callbacks. CLI startup has a
fresh-process benchmark. Separate memory diagnostics report Python retention/peak
and declared Q/visit/RNG bytes, excluding native allocator/process overhead.

<div align="center">

```mermaid
sequenceDiagram
    participant App as Policy-training app
    participant Driver as One-shot collector
    participant Bridge as PettingZoo-to-skrl
    participant Core as Core environment
    participant Backends as Owned learner backends
    participant Files as Validated data artifacts
    App->>Driver: Create segment with bound actors
    Driver->>Bridge: Reset with derived segment seed
    Bridge->>Core: Reset fresh context
    Driver->>Backends: Begin compatible player/game/history
    loop Completed joint rounds
        Driver->>Backends: Prepare both actions from prior snapshot
        Driver->>Bridge: Step both actions once
        Bridge->>Core: Commit one joint transition
        Core-->>Driver: Real final views and boundary facts
        Driver->>Backends: Required sample delivery once each
    end
    Driver->>Backends: Finish segment context
    Driver->>Bridge: Close
    App->>Backends: Snapshot all persistent owners
    App->>Files: Atomic checkpoint then inference/report exports
    Note over App,Files: Restore validates a new experiment without mid-segment replay
```

</div>

Dataset-backed experiments use the same live collector as policy opponents. Training snapshots a finite action sequence with its codec, catalogue, source and digest. Chronological partitions delimit training, validation and test segments. A private cursor advances on matching committed delivery. The learner sees its permitted observation and receives the new live reward. See [dataset training](datasets-architecture.md#input-and-dependency-boundaries) for projection, cutoff and resume semantics.

## Implemented approximate neural policies

PPO and DQN now extend the tabular catalogue through optional Torch modules in the owning policy and neural-support packages. `neural-policy-support` supplies framework-free inference contracts,
feature windows, architecture identities and deterministic input projection/tokenization. Optimization configuration is policy-owned.
`actor-critic-policy` and `deep-q-policy` expose lazy builders; their `torch` extras select shared numerical dependencies and lazy construction loads the selected implementation. Concrete RPS app bindings own named configurations, dataset field selections and trained weights.

The existing trainer handles numeric histories, Fourier numeric Transformers,
learned news fusion and a two-tower model with rotary text positions. Dataset
providers own point-in-time source records; task bindings own observations and
rewards. The engine and normal catalogue/help paths import no numerical backend.
The [deep learning architecture](deep-learning-architecture.md) records dependency
direction, the direct-PyTorch neural backend decision, causal splits and inference
artifact guarantees. See the [training guide](train-market-rl.md) for all seven IDs.

## Later neural predictor

As the history window grows, enumerating every joint history becomes expensive. The proposed predictor would instead estimate the opponent's next-move distribution from examples and use the known payoff matrix to choose a response.

A small fixed-window neural classifier is sufficient to establish the
pipeline. Its model and encoder live in the policy library so training and
inference share their definitions. A trajectory collector and training application
remain separate from the engine.

The classifier produces a probability distribution over the catalogue. For row
`i` of reward matrix `M` and predicted opponent probabilities `p`, the action
selector maximizes `sum_j M[i, j] * p[j]`. It uses the whole distribution rather
than assuming that responding to the most likely individual move is equivalent.
Tie-breaking is an explicit, reproducible selection strategy.

Long histories are represented as observed sequences or private recurrent memory;
the implementation does not enumerate every possible history. Model metadata
declares its history length, encoding, choice ordering, and schema compatibility.
Loading a model for a different catalogue requires compatible metadata or a
different model.

## Later supervised collection, training, and deployment sequence

A predictor can appear accurate if its training features accidentally include the move it is supposed to predict. The proposed pipeline pairs each pre-round history with the subsequently revealed move and uses the same encoder at deployment.

<div align="center">

```mermaid
sequenceDiagram
    autonumber
    participant Job as Training job
    participant Collector as Collector
    participant Bridge as Bridge
    participant Env as Environment
    participant Policies as Policies
    participant Data as Dataset
    participant Model as Model
    participant Artifact as Artifact store
    participant Live as Policy loader
    Job->>Collector: Collect seeded sessions
    Collector->>Bridge: Reset session
    Bridge->>Env: Reset fresh environment
    Env-->>Bridge: Initial permitted observations
    Bridge-->>Collector: Standard per-player observations
    loop Each collected interaction
        Collector->>Policies: Obtain choices from pre-step observations
        Policies-->>Collector: Joint choices
        Collector->>Bridge: Step with both choices
        Bridge->>Env: Apply joint action
        Env-->>Bridge: Transition, rewards, next state
        Bridge-->>Collector: Per-player results and episode status
        Collector->>Data: Append pre-decision context and revealed target
        Collector->>Policies: Deliver permitted feedback
    end
    Job->>Data: Split sessions or chronological target intervals
    Data-->>Job: Training and held-out examples
    loop Training minibatches
        Job->>Model: Encode past context and fit supervised objective
    end
    Job->>Model: Evaluate held-out predictions and game decisions
    Job->>Artifact: Save parameters and compatibility metadata
    Live->>Artifact: Load compatible artifact
    Artifact-->>Live: Parameters and encoder specification
    Note over Artifact,Live: Gameplay does not import the training application
```

</div>

Every example uses only information available before its decision. The revealed
opponent choice is its label. Fit preprocessing only on training data. Split
sessions or chronological target intervals so training examples cannot contain
held-out targets; explicitly account for context overlap at boundaries.

Use predictable opponents as positive learning cases and an independent random
opponent as a negative control. Report predictive quality and resulting rewards
against simple baselines. Avoid flaky correctness tests based on a stochastic
model achieving a narrow performance threshold in a short run.

Plain PyTorch remains the supervised neural toolkit. The implemented RL approximation path uses the optional Torch modules owned by the PPO and DQN policy packages
described above. The tabular path retains its skrl integration.
