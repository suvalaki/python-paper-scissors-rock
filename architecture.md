# Game engine architecture

Status: Phase 1 is implemented: contracts, scalar environment/runtime/history,
random/fixed policies, console application, instrumentation, performance evidence,
and a recorded decision to retain the scalar baseline. The
[deterministic policy catalogue](packages/policies/README.md) adds ten strategies
through the existing decision and feedback boundaries. Phase 2A now targets skrl
tabular SARSA and Q-learning through PettingZoo Parallel; Phase 2B retains the
later supervised neural predictor. T0's framework-free contracts and finite-history
encoder, T1's PettingZoo-to-skrl adapters and T2's learner backends are implemented;
T3's independent SARSA and T4's Q-learning policies are implemented. T5 training
and portable artifacts are implemented and under review. The [tabular implementation plan](docs/tabular-implementation-plan.md)
defines issue dependencies, test gates, and independent validator reviews.

Implementation tracking: [roadmap](https://github.com/suvalaki/python-tic-tac-toe/issues/11)
and [step 0](https://github.com/suvalaki/python-tic-tac-toe/issues/1). The
[native pyperf benchmark migration](https://github.com/suvalaki/python-tic-tac-toe/issues/23)
follows the [shared callback implementation](https://github.com/suvalaki/python-tic-tac-toe/issues/21)
in the review stack.

## 1. Architectural boundaries

The game engine is a reusable library for simultaneous decisions over a finite
choice catalogue. It contains the environment, orchestration, public contracts,
history abstraction, and adapters for communicating with policies.

The concrete rock-paper-scissors app, reusable game-cli console library, concrete
policy libraries, learning integration and training machinery are separate workspace projects. The console application
and engine normally execute in one process. An external policy executable runs in
another process behind an engine-owned adapter.

Version zero uses standard-library data structures in the engine core. NumPy is
not a core dependency. Performance instrumentation and a measured optimization
gate precede learning integrations and additional policies.

### 1.1 High-level architecture

Solid arrows describe calls or data delivery. Dashed arrows describe assembly,
shared model definitions, or produced artifacts. Subgraphs identify ownership and process
boundaries, rather than separate services.

```mermaid
flowchart TB
    Person["Human player"]
    subgraph Gameplay["Gameplay process"]
        subgraph Console["Console application"]
            Assembly["Settings and assembly"]
            Terminal["Human participant and renderer"]
        end
        subgraph Engine["Game engine library"]
            Runner["Match runtime"]
            Middleware["Operation middleware"]
            Callbacks["Typed callback delivery"]
            Observers["Logging and timing observers"]
            Environment["Environment and public state"]
            Rules["Matrix reward rules"]
            History["History API and in-memory store"]
            PolicyAPI["AI participant and policy API"]
            Remote["Remote adapter - later"]
            Channel["Typed client, codec, channel"]
        end
        subgraph Local["In-process policy libraries"]
            Builtins["Random, fixed, and history-aware policies"]
            Tabular["Independent SARSA and Q-learning policies"]
            Backend["Optional skrl policy backend"]
            Support["Shared framework-free policy support"]
            Predictor["Neural policy, model, encoder - later"]
        end
    end
    subgraph External["External policy process - later"]
        Host["Policy host"]
        Hosted["Policy and private state"]
    end
    subgraph Learning["Learning applications - separate execution"]
        Training["Tabular collector and experiment runner"]
        NeuralTraining["Later supervised neural trainer"]
        Bridge["Core to PettingZoo Parallel"]
        SkrlBridge["Stock skrl PettingZoo wrapper and typed adapter"]
        Artifact["Value table or model artifact and metadata"]
    end
    Person <-->|"Terminal I/O"| Terminal
    Assembly -. injects components .-> Runner
    Terminal <-->|"Participant and renderer API"| Runner
    Runner --> Environment
    Environment --> Rules
    Runner --> History
    Runner --> Middleware
    Runner --> Callbacks
    Assembly --> Middleware
    Terminal --> Middleware
    Middleware --> Callbacks
    Callbacks --> Observers
    Runner <-->|"Decisions and permitted feedback"| PolicyAPI
    PolicyAPI --> Builtins
    PolicyAPI --> Tabular
    Tabular --> Backend
    PolicyAPI --> Predictor
    PolicyAPI --> Remote
    Remote --> Channel
    Channel <-->|"Local IPC"| Host
    Host --> Hosted
    Training --> SkrlBridge
    Bridge --> Support
    SkrlBridge --> Bridge
    Bridge --> Environment
    Training --> Backend
    NeuralTraining --> Bridge
    NeuralTraining -. shared model definitions .-> Predictor
    NeuralTraining --> Artifact
    Training --> Artifact
    Artifact -. loaded by .-> Predictor
    Artifact -. loaded by .-> Tabular
```

Gameplay and collection reuse the environment implementation, not the same live
environment instance. Exactly one driver advances an instance: the match runtime
or a training collector. An external trainer does not also run the interactive
match loop.

### 1.2 Responsibilities

| Component | Owns | Dependencies it consumes |
|---|---|---|
| Environment | Canonical state, permitted observations, joint-action validation, transitions, and rewards | Domain types and rules contract |
| Rules | Choice-pair reward evaluation | Validated game specification |
| Match runtime | Participant coordination, hidden pending choices, round budget, lifecycle, and result delivery | Environment, participant, history, feedback, and renderer contracts |
| Callback middleware | Correlated operation start, success, skipped, and failure events around typed calls; trusted commit hook before observers | Callback publisher contract |
| Callback dispatcher | Ordered observer delivery, bounded diagnostics, and process-control propagation | Typed callback contract |
| Logging and timing observers | Diagnostic formatting and bounded measurement aggregation | Lifecycle events; injected logger or clock and measurement sink |
| Benchmark application | Validated workload assembly and native pyperf benchmark registration | Engine/application APIs; Pydantic Settings; pyperf worker, calibration, and result lifecycle |
| Diagnostic command | Callback operation statistics, retained-history allocation tracing, and optional cProfile binary | Shared workload settings, callback telemetry, and standard-library profiling tools |
| Human participant | Terminal text conversion, input retries, and cancellation | Participant contract and injected terminal interfaces |
| AI participant | Obtaining decisions from a policy | Participant and policy contracts |
| Policy | Action selection, encoding, private context, and policy-owned online updates | Declared observation/action capabilities and optional feedback contract |
| Policy settings and builder | Validated policy parameters, catalogue compatibility, and construction of policy-owned components | Generic builder contract; optional configuration framework |
| History store | Ordered appends and read-only retrieval | Typed record contract |
| Renderer | Presentation of prompts, progress, and results | Presentation contract and public records |
| Remote-policy adapter | Mapping policy operations to a typed remote client | Policy, feedback, and communication contracts |
| PettingZoo bridge | Standard learning-facing representation of the environment | Core environment and PettingZoo |
| skrl environment adapter | Stock Parallel-wrapper construction, tensor validation and typed player bindings | PettingZoo bridge, skrl wrapper and optional PyTorch |
| Tabular support | Finite state encoding, table metadata and generic learner/action contracts | Engine and standard library |
| skrl policy support | Backend agent/model assembly, required updates, prepared-action handoff and owned RNG context | Tabular contracts, skrl and optional PyTorch; no environment driver |
| Training application | Collection, experiment schedules, evaluation, and artifacts | skrl environment adapter and reusable policy backends |

Reward calculation and canonical score updates belong to the environment. The
runtime reports those results rather than independently maintaining another score.
Operational diagnostics are separate from replayable domain history.

### 1.3 Library dependencies

```mermaid
flowchart LR
    App["rock-paper-scissors app"] --> CLI["game-cli library"]
    CLI --> Engine["Game engine public API"]
    App --> Random["Random policy"]
    App --> Fixed["Fixed policy"]
    App --> Histories["Ten independent history-policy libraries"]
    Histories --> Support["Shared policy support library"]
    Histories --> Engine
    Support --> Engine
    Random --> Engine
    Fixed --> Engine
    Bridge["PettingZoo bridge"] --> Engine
    Bridge --> PZ["PettingZoo dependency"]
    Bridge --> Support
    SkrlBridge["game-skrl integration"] --> Bridge
    SkrlBridge --> Skrl["skrl and PyTorch"]
    SkrlBridge --> Support
    Backend["skrl-policy-support"] --> Support
    Backend --> Skrl
    Sarsa["sarsa-policy"] --> Backend
    QLearning["q-learning-policy"] --> Backend
    App -. optional learning assembly .-> Sarsa
    App -. optional learning assembly .-> QLearning
    Sarsa --> Support
    QLearning --> Support
    Training["Tabular training application"] --> SkrlBridge
    Training --> Sarsa
    Training --> QLearning
    NeuralTraining["Later next-move trainer"] --> Bridge
    NeuralTraining --> Neural["Next-move policy library"]
    Neural --> Engine
    Neural --> Torch["PyTorch dependency"]
```

The engine does not import concrete policy libraries or the console application.
Application assembly chooses implementations. The engine core imports neither
PettingZoo nor PyTorch nor NumPy. Optional dependencies are scoped to the package
or extra that needs them, with no eager optional imports from the engine root.
The existing rule policies keep their current dependencies. Framework-free
tabular contracts/encoding extend `policy-support`; optional backend code lives
in `packages/skrl-policy-support`. Selecting an adaptive tabular policy may load
skrl/Torch, while the engine and baseline CLI remain independently installable.
All concrete policy classes, settings and builders stay in their own policy
projects; neither support library imports a concrete policy.

### 1.4 Engine, policy support and training ownership

The engine defines the public contracts that a participant must satisfy.
`policy-support` provides reusable policy implementation mechanics; a policy can
implement the engine contracts directly without using that library. Keeping a
separate distribution is an organizational choice, rather than a requirement
imposed by standard-library dependency size.

| Package | Owns | Does not own |
|---|---|---|
| `game-engine` | Game specification, canonical state, reward evaluation, transitions, gameplay policy/feedback contracts, runtime, match history, callbacks and middleware | Private policy encoders, value tables, optimizers or experiment schedules |
| `policy-support` | Shared policy lifecycles, private memory primitives, response selection, finite-history encoders, framework-free table data/metadata, learner capability contracts and portable inference-table validation | Canonical game state, a second match runtime, concrete policy algorithms or a training driver |
| `skrl-policy-support` | Concrete skrl model/agent assembly, required value updates, exploratory action handoff, owned RNG and backend snapshots | Environment advancement, experiment scheduling or concrete policy configuration |
| Each project under `packages/policies/` | One named policy, its settings/builder, and its adaptive/frozen components where applicable | Other concrete policies or experiment orchestration |
| `packages/policy-training` | One-driver collection, experiment settings, reconstructible opponent schedules, training checkpoints, held-out evaluation and measurement commands | A second update formula, gameplay optimizer calls or policy inference prerequisites |

Similar representations have distinct lifetimes and meanings. Engine history is
the completed match log; policy memory is an algorithm's private bounded context
or sufficient statistics. Environment state is the canonical public game state;
a tabular state ID encodes a declared player-relative history. Rules evaluate one
committed action pair; best-response selection maximizes expected reward against
an opponent distribution using that same specification.

The engine validates match progress. Policy support validates delivery into private
policy state, including prepared-action identity and missing feedback. Shared
`validate_start` and `completed_sample` helpers serve both history and table policy
bases. Their lifecycles remain separate because rule policies reset private memory,
whereas learned policies retain values, distinguish segment endings and quarantine
uncertain updates. Neither reimplements environment reward or score calculation.

Dependencies flow from training and concrete policies toward support and then the
engine. The engine imports no support, policy, trainer or numeric framework.
`policy-support` imports no concrete policy, trainer, skrl or Torch; its optional
settings namespace uses Pydantic Settings. The optional backend depends on pure
support, and training depends on the backend and environment integrations. Frozen
table loading and gameplay therefore do not require the training application.

## 2. Contracts and structured data

Contracts belong to the engine's public API. They live in focused `base.py`
modules. Each concrete component has its own implementation module.

### 2.1 Generic relationships

The environment contract declares its state, observation, action, and transition
relationships. A policy consumes that environment's observation type and returns
its accepted action type. The participant, remote client, codec, and storage
contracts preserve those relationships through their inputs and outputs.

- Declare generic parameters and capability bounds on explicit base protocols or
  abstract classes before concrete implementations.
- Express required observation capabilities through typed protocols, not reflection
  or unrestricted dictionaries.
- Keep the decision contract separate from feedback and session lifecycle
  capabilities. Declare the combined contract for a component requiring both.
- Register feedback receivers during assembly. The runtime publishes typed game
  events without checking whether a policy uses a learning algorithm.
- Represent meaningful success, cancellation, and failure variants structurally.
  Use enums or literals for closed identities and event categories.
- Use dataclasses for trusted domain records, Pydantic Settings for configuration,
  and validated schemas at untrusted input or wire boundaries.
- Preserve concrete types during conversion. Returning `Any` or an untyped payload
  from an adapter is not an acceptable interface.

Different strategies are separate named implementations. Configuration selects
and composes components; a mode flag does not turn one implementation into several
behaviours.

### 2.2 Data contracts

| Data | Shape and ownership |
|---|---|
| Game specification | Immutable finite catalogue, typed choice identities, stable row/column ordering, and reward specification |
| Public state | Completed-round index, canonical scores, and the latest completed public result where applicable |
| Observation | Information permitted for one player at a decision boundary, with the applicable public game specification |
| Joint action | Exactly one valid committed choice for each player |
| Completed transition | Decision identity, pre-decision public context, both revealed choices, rewards, and resulting public state |
| Policy feedback | Player-visible session start, completed-transition, and session finish events |
| Round boundary facts | Continuation, environment termination, or round-budget cutoff attached to the committed player transition before required delivery |
| Learning sample | Typed state/action identities, reward, next-state identity, decision identity and classified boundary; prepared by policy/collector adapters |
| Session outcome | Completed, cancelled, or failed result, retaining the last confirmed transition and failure context |
| History query result | Immutable sequence or bounded window of typed completed records |
| Model artifact metadata | Choice ordering, observation/encoder schema version, context specification, and model version |

Initially, the public state and state portion of the observation reuse the same
immutable representation. A player's identity and public game specification can
be supplied as stable session context. Pending choices and private policy memory
are never included in the other player's observation.

Sharing a representation initially does not require future environments to expose
their complete internal state. The generic environment contract keeps state and
observation types distinct.

### 2.3 Rules and matrix invariants

Let `C` be the choice count. A matrix entry at row `i`, column `j` is the first
player's reward for the corresponding pair of choices. The initial symmetric,
zero-sum rule implementation gives the second player its negative.

Validate once at construction:

- The catalogue is non-empty, choice identities are unique, and ordering is stable.
- The matrix has exactly `C` rows and `C` columns, with finite numerical rewards.
- Diagonal entries are zero and swapping choices reverses the reward.
- Configured choices resolve to identities in this catalogue.

Exact comparisons suit integral rewards. If floating rewards are supported, the
validation tolerance is explicit in that rule specification. Independent rewards
for both players are a separate rule implementation.

The rules make no assumption that the choice count is odd or that all configured
catalogues have balanced strategies. Dense matrix storage is quadratic in `C`;
very large or sparse action sets would require a separately evaluated strategy.

### 2.4 History and state lifetimes

The initial history interface supports append and read operations. Its in-memory
implementation starts empty for each match and records only completed transitions.
Existing records are not mutated or replaced. Append order follows decision order.

| State | Initial lifetime |
|---|---|
| Environment state and history store | One match |
| Pending choices | One uncommitted round, private to the runtime |
| Policy history window or recurrent state | Fresh per match for the initial implementations |
| Model parameters | Policy instance lifetime, including policy-owned online updates |
| Planned tabular values and learner counters | Retained across training segments until explicit reset or compatible checkpoint restore |
| Planned history encoder and prepared action | Fresh per segment; close/discard on terminal, cutoff, cancellation or fault |
| Durable restored history or checkpoints | Future explicit loading capability |

A history store is not passed to a policy as a mutable dependency. Policies receive
permitted feedback and can maintain their own bounded context. An explicit
observation/context provider can later supply a prepared history window or seeded
initial context.

The store's complete session log and a policy's bounded context have different
retention requirements. Avoid copying the entire session log on every append or
decision. A future SQLite adapter supplies persistence with explicit session and
retention settings, while preserving the record contract.

## 3. Runtime lifecycle and state machine

One interaction step resolves a pair of choices. The match round limit is an
external execution budget. Reaching it produces a completed match result; it does
not manufacture a rule-defined terminal state inside the continuing environment.

The learning bridge distinguishes termination from truncation. For this continuing
matrix environment, an externally imposed horizon maps to truncation. Future
rule-defined terminal states use termination. Cancellation and execution failure
remain explicit outcomes, with partial training trajectories handled deliberately
by the collector.

### 3.1 Match runtime states

```mermaid
stateDiagram-v2
    state Boundary <<choice>>
    [*] --> Created
    Created --> Initializing: Validated settings
    Initializing --> Ready: Fresh environment and history
    Initializing --> Failed: Setup error
    Ready --> Collecting: Prepare permitted observations
    Collecting --> Collecting: Human input retry inside adapter
    Collecting --> Resolving: Both choices available
    Collecting --> Cancelled: Input closed or interrupted
    Collecting --> Failed: Invalid policy result or decision failure
    Resolving --> Recording: Joint transition committed
    Resolving --> Failed: Transition rejected
    Recording --> Delivering: Record appended
    Recording --> Failed: Recording failure
    Delivering --> Boundary: Feedback and presentation completed
    Delivering --> Failed: Required receiver failure
    Boundary --> Ready: Budget remains
    Boundary --> Completed: Round budget reached
    Completed --> Finalizing
    Cancelled --> Finalizing
    Failed --> Finalizing
    Finalizing --> Closed: Session notifications and cleanup
    Closed --> [*]
```

These are orchestration states, not additional observation fields or a mutable
string mode in the environment. Model meaningful results with explicit types.

A cancellation before joint commitment leaves environment state and history
unchanged for that round. An error after commitment must retain the committed
transition identity; cleanup, notification, or rendering failures do not replay
the action or pretend it never happened. Durable transaction guarantees will be
defined with the first persistent store.

The first implementation fails the session explicitly on an invalid AI response
or required-component failure. A forfeit or fallback policy would be a separately
declared strategy. Cleanup preserves the original outcome and records additional
cleanup errors separately.

### 3.4 Runtime callbacks and middleware

`Callback[EventT]` consumes events; `Callbacks[EventT]` publishes them and exposes
bounded observer diagnostics. `CallbackDispatcher` synchronously fans out to a
fixed tuple of observers in registration order. `OperationMiddleware[StageT]`
preserves each operation's result type through `call`, `commit`, and `teardown`.
`CallbackMiddleware` implements that port; `NoopMiddleware` provides the plain
execution path. The domain environment has no instrumentation dependency.

The engine separates these responsibilities into sibling namespaces.
`contracts.middleware.base` defines `OperationMiddleware` and `ResultClassifier`;
`contracts.middleware.models` owns operation stages, scopes, invocation identity,
and completion. Those modules and `middleware.noop` import independently of
callback delivery and the game runtime. `callbacks` owns event envelopes,
dispatch, observer diagnostics, and logging. `middleware.callbacks` supplies the
concrete bridge from operation execution to callback publishing. Applications and
measurement code import shared operation types from the middleware contract.

Engine stages cover session execution, history creation and reads, reset, each
player decision, transition, history append, each feedback delivery, rendering,
round delivery, and cleanup. Events carry a unique source/sequence invocation,
stage, and application/session/round/player scope. Start events expose metadata,
never pending choices. Successful and failed operations close their invocation.
A cancelled decision closes its round as skipped; only successfully delivered
rounds contribute round-latency samples.

The runtime records committed progress immediately after `environment.step`
returns, before any finish observer. `RoundCommitted` then exposes the completed
transition before history append. Required history, policy feedback, and renderer
failures remain session failures; observers do not replace those components.
`SessionEnded` follows finalization and the session span. Its report is a snapshot;
the returned report also includes errors from delivering that final notification.
Diagnostics are snapshots of the publisher's lifetime, including application
setup; assemble a fresh publisher when independent runs need separate counts.

Ordinary observer exceptions become `callback_diagnostics`, separately from
required-component diagnostics. The dispatcher retains at most 32 bounded
messages by default and counts excess failures without retaining exceptions or
tracebacks. One failing observer does not block later observers. Process-control
exceptions (including `KeyboardInterrupt`, `SystemExit`, and cancellation) fan
out, then propagate. Failure notification never replaces an existing operation
exception. Every owned close is attempted in reverse acquisition order; a
cleanup-start observer cannot prevent the actual close. The first process-control
exception survives later cleanup failures.

Resources are deduplicated by identity. A plan owning concrete resources can run
once; resource-free plans can start fresh sessions. Exactly one driver may use an
environment instance at a time. A plan rejects reentry through the final session
notification, then releases its execution lease. Callback registration is fixed for a run, and
callbacks must be passive, synchronous, and bounded: this interface is not a
thread-safe event queue, sandbox, timeout mechanism, or durable audit log. Event
envelopes are frozen; arbitrary generic payloads retain their owner's mutability
contract. Observers must not mutate them or the environment.

The game application extends the stage type with configuration, assembly, prompt,
input waiting, input validation, and output. Its `GameApplication` shares one
publisher with the engine while leaving terminal types out of the engine. The
benchmark application's callback workloads and diagnostic command register
`TimingCallback` on that same interface, with an explicit stage-to-operation
labeler and injected clock/sink. They reject incomplete or faulted telemetry.
Plain gameplay continues when optional logging or measurement fails. Native
pyperf files retain pyperf's partial-result behavior when a benchmark suite fails;
a successful command is required to establish suite completion.

```mermaid
sequenceDiagram
    participant Runtime as Match runtime
    participant Middleware as Operation middleware
    participant Events as Callback dispatcher
    participant Observer as Logging or timing observer
    participant Env as Environment
    Runtime->>Middleware: commit(transition, step, record progress)
    Middleware->>Events: OperationStarted(metadata)
    Events->>Observer: on_event(start)
    Middleware->>Env: step(joint action)
    Env-->>Middleware: Completed transition
    Middleware->>Runtime: Record committed progress
    Middleware->>Events: OperationFinished
    Events->>Observer: on_event(finish)
    Note over Events,Observer: Ordinary observer errors become bounded diagnostics
    Middleware-->>Runtime: Same transition
    Runtime->>Events: RoundCommitted(record)
    Runtime->>Runtime: Append history, deliver feedback, render
```

### 3.2 Interactive round sequence

```mermaid
sequenceDiagram
    autonumber
    actor User as Human
    participant Input as Console input
    participant Runtime as Match runtime
    participant Env as Environment
    participant AI as AI policy
    participant History as History store
    participant View as Console renderer
    Runtime->>Env: Read permitted pre-round observations
    Env-->>Runtime: Immutable public snapshot
    Runtime->>Input: Request human choice
    Input->>View: Present available choices
    View-->>User: Prompt
    loop Until a valid choice
        User->>Input: Terminal text
        Input->>Input: Parse and validate
        opt Invalid input
            Input->>View: Present validation feedback
            View-->>User: Retry prompt
        end
    end
    Input-->>Runtime: Typed choice
    Runtime->>AI: Request choice from same pre-round snapshot
    Note over Runtime,AI: Human pending choice is excluded
    AI-->>Runtime: Typed choice
    Runtime->>Env: Apply joint action
    Env-->>Runtime: Completed transition and new public state
    Runtime->>History: Append completed record
    History-->>Runtime: Append confirmed
    opt Feedback receiver registered during assembly
        Runtime->>AI: Deliver permitted completed-transition feedback
        AI->>AI: Update private context and optional learner
        AI-->>Runtime: Feedback accepted
    end
    Runtime->>View: Render completed result
    View-->>User: Revealed choices and result
```

Sequential calls do not reveal the opponent's pending action. Concurrent execution
is unnecessary for simultaneity of information. Human input retries remain inside
the console participant, and domain validation is repeated at the environment
boundary.

### 3.3 Cancellation sequence

```mermaid
sequenceDiagram
    autonumber
    participant Input as Console input
    participant Runtime as Match runtime
    participant Env as Environment
    participant History as History store
    participant Receivers as Lifecycle sinks
    participant View as Renderer
    Runtime->>Input: Request choice
    Input-->>Runtime: Explicit cancellation
    Note over Runtime,History: No joint action, state advance, or history append
    Runtime->>Receivers: Deliver session-finished event
    Runtime->>View: Present cancelled session result
    Runtime->>Runtime: Release owned resources
```

## 4. Console application and component assembly

The runnable console/TUI package is `apps/rock-paper-scissors`. It owns play
assembly, presentation, command schemas and game benchmark profiles. The separate
`game-definition` project owns Gesture/catalogue/rewards; sibling policy projects
own concrete inference settings and optional training. `packages/game-cli` is a reusable matrix
console library. Neither it nor the engine, policies, trainer or benchmark machinery
imports this application.

A `MatrixConsoleDefinition[ActionT]` composes the typed MatrixSpecification,
InputParser and PresentationFactory. `GameApplication[ActionT]` receives it plus a
CommandConfiguration[ActionT]. Its abstract PlayCommand/PlayArguments/GameSettings
bases retain ActionT; concrete applications supply Pydantic Settings schemas and
CliApp parsing, named policy registration and build_opponent implementations.
ConfiguredOpponent carries the matching decision policy and explicit feedback
receivers. Construction still produces one SessionPlan with one environment driver.
Portable text-table restrictions belong to the concrete app command, not every
matrix console. Other applications can expose integer enum identities and their own
policy catalogue without editing this library.

`View[ModelT, ResultT]` declares presentation. GameView, HistoryView and StatusView
specialize the public matrix model; PlainGameView, PlainHistoryView and
PlainStatusView produce text. ConsoleViews and PlainPresentationFactory assemble
these independently replaceable parts. CatalogueLabels validates input/display
names without reading an action's enum value. A typed parser handles names,
positions, retries and cancellation.

The optional game-cli[tui] namespace adds TuiView[ModelT, WidgetT], a generic
TextualView adapter, named game/history/status widget views and MatrixTui. The
screen posts public presentation messages from a single worker running the existing
GameApplication/SessionPlan. Prompt tokens distinguish retries and reject stale or
duplicate submissions. Closing input unblocks the worker; an actual completion
signal distinguishes a finished thread from a cancelled framework wrapper. Display
history is bounded and reconciles the final committed record after delivery failure.
No view or UI observer updates a policy or independently steps an environment.

```mermaid
flowchart LR
    App[rock-paper-scissors assembly] --> Definition[Typed game definition]
    App --> Settings[Concrete Pydantic command schemas]
    App --> Plain[Plain view composition]
    App --> TUI[Optional TUI view composition]
    Definition --> CLI[Reusable game-cli]
    Settings --> CLI
    Plain --> CLI
    TUI --> CLI
    CLI --> Runtime[One SessionPlan / match driver]
    Runtime --> Environment[Matrix environment]
    Runtime --> Feedback[Policy-owned feedback updates]
    Runtime --> Views[Game / history / status contracts]
```

`rock-paper-scissors` and `python -m rock_paper_scissors` launch the standard app;
`matrix-game` remains its command alias. Deliberate Python API moves and reusable
assembly examples are documented in [the application guide](docs/application-separation.md).
Game-specific dataset packages mirror their reusable providers under
[the app](apps/rock-paper-scissors/datasets/README.md). Generated data/cache roots
are separate. The [dataset proposal](docs/datasets-architecture.md) retains typed
classifiers and mappings, chronological partitioning and exactly-one-update rules.

## 5. Policies, learning, and framework integration

### 5.1 In-process policies

The [independent policy libraries](packages/policies/README.md) add reactive rules,
empirical frequency responses, conditional responses, and bounded joint-context
matching. Their generic matrix-specific builder preserves the combined decision
and feedback capability through shared primitives in `packages/policy-support`.
Every policy has its own project, source, builder, settings, and tests directly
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

Current rule-policy inference and builder modules require only the engine and
standard library.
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

### 5.2 PettingZoo-to-skrl integration

The selected learner is **skrl with its PyTorch backend**, using its tabular
`SARSA` and `Q_LEARNING` agents. The environment path is:

```mermaid
flowchart LR
    Collector["One collection driver"] --> Binding["game-skrl typed bindings"]
    Binding --> Stock["skrl PettingZooWrapper"]
    Stock --> Parallel["game-pettingzoo Parallel environment"]
    Parallel --> Core["Core matrix environment"]
    Collector --> Agents["One learner backend per player"]
    Agents --> Tables["Finite Q-tables"]
```

`packages/integrations/game-pettingzoo` translates our environment into standard
PettingZoo Parallel reset/step results. `packages/integrations/game-skrl` constructs the
existing `skrl.envs.wrappers.torch.wrap_env(..., wrapper="pettingzoo")` and binds
its results to our typed per-player collection contracts. Reuse that stock
wrapper; do not create another tensor-conversion implementation. These two
adapters are separate from policy-owned value updates. They are now implemented;
see the [Parallel API contract](packages/integrations/game-pettingzoo/README.md) and
[typed collection contract](packages/integrations/game-skrl/README.md).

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
tests without silent skips. Neither integration is a dependency of the engine,
existing policies or CLI. T2 remains responsible for actual skrl learner adapters.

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

### 5.3 Finite-history value policies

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

| Boundary | Learning treatment |
|---|---|
| Continuing completed round | One update from its real next observation |
| True environment termination | Reward-only target; no future-value bootstrap |
| Round-budget cutoff | Bootstrap from the actual final observation, then reset segment context |
| Cancellation before another commitment | No synthetic transition or extra reward/update |
| Failure or missing feedback | Retain confirmed progress; invalidate uncertain learner state and require explicit reset/restore before reuse |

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

#### 5.3.1 Learner and action contracts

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
policies. The implemented [backend contract](packages/skrl-policy-support/README.md)
uses public skrl model/agent calls to construct tables, record transitions
and update. Do not copy update kernels or mutate private library fields.
`sarsa-policy` and `q-learning-policy` each own their settings, builder, concrete
policy and dedicated tests, with the same layout as the existing policy projects.

The [SARSA policy package](packages/policies/sarsa-policy/README.md) now composes
these contracts. Framework-free shared lifecycle types distinguish idle, ready,
chosen, ended and faulted states. Settings/builders remain policy-owned; a generic
feedback-settings base lets the CLI register the combined capability explicitly.
Frozen evaluation uses immutable canonical table data without importing a learner.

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

The SARSA update samples a next action inside the library's policy call. Capture
that prepared action and return **the same action** at the next decision. Calling
the stock action method again can resample and break trajectory SARSA semantics.
A model/action handoff adapter must establish this property without replacing
the library's update formula. Q-learning uses the maximum next-state value and
prepares its next behavior action after the update. Repeated choose requests
return the prepared action without consuming RNG or applying another update.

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

Required learner updates use policy feedback or the collector's typed delivery
path. Optional logging/measurement callbacks observe them and must not become
the update trigger. On an uncertain backend exception, fail the session and
quarantine that learner; automatic replay cannot promise exactly-once mutation.
Initial checkpoint resume is supported only at a completed segment boundary.
Inference exports and resumable checkpoints are different artifact types.

#### 5.3.2 Supported progression and dependency evidence

The first batch implements independently packaged SARSA and Q-learning, reusing
skrl agents. Q-learning with gamma=0 supplies the immediate reward-value baseline.
Expected SARSA, tabular Double Q-learning, SARSA(lambda), Dyna-Q and Minimax-Q
remain support-gated proposals. skrl's neural DDQN is not tabular Double Q-learning.
Adding one requires verified backend support or an explicit new design; do not
silently introduce custom kernels or neural approximation to fill a gap.

A temporary Windows/Python 3.13.14 probe used skrl 2.1.2, PettingZoo 1.28.0 and CPU
PyTorch 2.15.0. Both agents passed hand-calculated normal/terminal/cutoff updates
and a small two-agent stock-wrapper rollout. This is compatibility evidence,
not completion of the forthcoming encoder, exploratory SARSA handoff, RNG,
artifact, Linux, or application tests. Establish a locked CPU dependency set in
the integration stage; T0 adds no learning framework dependency.
Pin published versions through uv and verify each supported platform rather than
tracking an unbounded development branch.
[skrl installation and release notes](https://skrl.readthedocs.io/en/latest/intro/installation.html).

### 5.4 Training, export and evaluation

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

#### 5.4.1 Implemented training boundary

The [policy-training application](packages/policy-training/README.md) composes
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

Live joint-action collection is the implemented training path. Dataset providers
and historical experience loading are under separate design review. A single-side
action series does not itself contain valid joint transitions, and arbitrary
logged behavior cannot silently become on-policy SARSA data. The generic storage
reader can carry declared record types without coupling the engine to providers.

The accepted provider layout keeps each reusable implementation in its own
project under `packages/datasets/`; shared mechanics live in
`packages/dataset-support`. A game can expose a separately packaged typed
specialization under `apps/rock-paper-scissors/datasets/` with a distinct name,
concrete settings/builder, action catalogue, mappings and application defaults.
Specializations compose provider algorithms, validation and caching. Stock-based
actions use injected finite category classifiers and typed category-to-action
mappings; three choices is not a provider invariant. These providers and offline
learning adapters remain separate implementation milestones, not part of T5.

### 5.5 Later neural predictor

After the tabular milestones, the supervised learning objective is prediction of the opponent's next
choice. A small fixed-window neural classifier is sufficient to establish the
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

### 5.6 Later supervised collection, training, and deployment sequence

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

Every example uses only information available before its decision. The revealed
opponent choice is its label. Fit preprocessing only on training data. Split
sessions or chronological target intervals so training examples cannot contain
held-out targets; explicitly account for context overlap at boundaries.

Use predictable opponents as positive learning cases and an independent random
opponent as a negative control. Report predictive quality and resulting rewards
against simple baselines. Avoid flaky correctness tests based on a stochastic
model achieving a narrow performance threshold in a short run.

Plain PyTorch remains the supervised neural toolkit. Future RL approximation
uses the selected skrl integration where its algorithm support fits; a different
backend requires its own reviewed decision and compatibility evidence.

## 6. Communication contracts and decisions

### 6.1 Boundaries

| Boundary | Initial communication |
|---|---|
| CLI and engine | Direct typed Python calls |
| Runtime and human participant | Direct participant calls plus renderer calls |
| Engine and in-process policies | Direct policy calls and registered feedback delivery |
| Training collector and bridge | Standard environment API calls |
| Engine and external policies | Future remote adapter implementing the same policy contract |

The remote-policy adapter uses a typed policy client. A message codec validates
and converts declared wire schemas. A framed channel sends and receives complete
frames. Process startup, monitoring, and shutdown are a separate responsibility.

These are narrow generic contracts. They do not collapse into a dictionary-based
`communicate` function. A framework such as gRPC can implement the typed client
while managing its own lower-level framing and transport.

### 6.2 Proposed external-policy default

Use JSON-RPC 2.0 over long-lived subprocess input/output pipes, with one compact
UTF-8 JSON message per line. Line framing is our convention, not a property of
JSON-RPC. Protocol messages use standard output; diagnostics use a separately
drained standard-error stream.

JSON-RPC defines request correlation, results, and errors independently of the
transport. Application schemas, compatibility negotiation, framing, deadlines,
and lifecycle handling remain ours. [JSON-RPC specification](https://www.jsonrpc.org/specification).
Python provides subprocess and pipe management in its standard library.
[Subprocess documentation](https://docs.python.org/3/library/subprocess.html).

The wire recommendation remains proposed until the IPC implementation milestone.
It does not block in-process gameplay or the first trained policy.

### 6.3 Cost-benefit comparison

Costs below are engineering and operational judgments for local policy binaries,
not measured latency, memory, or packaged-size results.

| Option | Benefits | Costs and limitations | Reason to choose it |
|---|---|---|---|
| Custom JSON over pipes | Small application-specific API; readable messages | Own correlation, errors, framing, schema evolution, and conformance behaviour | A deliberately tiny closed protocol |
| JSON-RPC over pipes | Established request/result/error conventions; readable; transport independent | Own typed application schemas, framing, deadlines, and process lifecycle; no generated application bindings | Current proposed balance for local executable policies |
| Protobuf over pipes | Schema-defined binary messages and generated language bindings | Schema compiler and runtimes; binary inspection; custom RPC and framing semantics | Generated cross-language contracts are a priority |
| gRPC with Protobuf | Generated service clients, streaming, and RPC infrastructure | Service lifecycle, endpoint setup, dependencies, code generation, and domain mapping | Independently hosted or shared model services |
| Cap'n Proto RPC | Schema-based binary representation and dependent-call pipelining | New tooling and bindings; limited current use for dependent-call pipelining | A measured workload benefits from its specific features |
| Custom messages using MessagePack | Cross-language binary encoding | Still own schemas and RPC semantics; requires suitable binary framing and inspection tools | Encoding or payload size is a measured bottleneck |
| ZeroMQ messaging | Worker routing and messaging patterns | Additional messaging runtime and queue lifecycle; still own application schemas and policy semantics | Many workers or asynchronous distribution become central |

Protocol capabilities are documented by their maintainers:
[Protobuf](https://protobuf.dev/overview/),
[gRPC](https://grpc.io/docs/what-is-grpc/core-concepts/),
[Cap'n Proto RPC](https://capnproto.org/rpc.html),
[MessagePack](https://msgpack.org/), and
[ZeroMQ](https://zguide.zeromq.org/docs/chapter1/).

MessagePack is a serialization choice and ZeroMQ is messaging infrastructure;
neither alone supplies a replacement application RPC contract. Protobuf can be
used over pipes without adopting gRPC. Binary encoding is not a guarantee of
better end-to-end performance or suitable large-tensor transfer.

### 6.4 External worker state machine

```mermaid
stateDiagram-v2
    [*] --> Stopped
    Stopped --> Starting: Launch executable and argument vector
    Starting --> Negotiating: Pipes established
    Starting --> Unhealthy: Startup failure
    Negotiating --> Ready: Compatible protocol and schema
    Negotiating --> Unhealthy: Incompatible handshake or timeout
    Ready --> Deciding: Decision request
    Deciding --> Ready: Valid correlated response
    Ready --> ReceivingFeedback: Completed-transition feedback
    ReceivingFeedback --> Ready: Feedback acknowledged
    Deciding --> Unhealthy: Timeout, EOF, or invalid response
    ReceivingFeedback --> Unhealthy: Delivery failure
    Ready --> Stopping: Shutdown requested
    Unhealthy --> Stopping: Fail active operation
    Stopping --> Stopped: Streams closed and process reaped
```

Session start and finish operate within a healthy worker lifetime. The policy
decides how those events affect context or learned parameters. Initially permit
one outstanding request per worker. A failed state-changing request is not
automatically retried; its effects may already have occurred.

### 6.5 External-policy decision sequence

```mermaid
sequenceDiagram
    autonumber
    participant Runtime as Match runtime
    participant Remote as Remote adapter
    participant Client as Typed RPC client
    participant Channel as Pipe channel
    participant Host as Policy host
    participant Policy as Hosted policy
    Runtime->>Remote: Choose from permitted observation
    Remote->>Client: Typed decision operation
    Client->>Channel: Encode request with session and decision identity
    Channel->>Host: Write request frame to input pipe
    Host->>Host: Validate schema and active session
    Host->>Policy: Choose from typed observation
    Policy-->>Host: Typed action and model version where applicable
    Host-->>Channel: Response frame on output pipe
    Channel-->>Client: Decoded response
    Client->>Client: Validate correlation, schema, and response category
    Client-->>Remote: Typed decision result
    Remote-->>Runtime: Action or explicit failure
    Note over Runtime,Policy: Post-round feedback uses the same ordered channel
```

Initialize models once. Negotiate wire version and model/catalogue compatibility
before a session. Use explicit message-size limits and separate startup and
operation deadlines. Validate returned actions again at the domain boundary.
An accepted feedback message precedes the next decision request; the policy owns
whether training is synchronous or uses internally published parameter snapshots.

Keep the runtime independent of wire exceptions through explicit failure types.
Retain the decision identity and policy version where relevant. Drain diagnostic
output without mixing it into protocol frames. Cleanup and failed-worker handling
belong to the process manager and remote adapter.

## 7. Performance design

### 7.1 Version-zero baseline

The core engine uses standard-library types: immutable dataclasses, tuples,
enums, lists or deques with clear ownership, and injected random generators.
NumPy and PyTorch are excluded from its mandatory dependencies and imports.
Pydantic Settings belongs to optional policy configuration and application
composition; optional wire validation
does not force framework imports through the core public API.

Represent the scalar reward matrix as a validated immutable tuple of rows. A
single pair lookup is constant time. The control loop operates on typed scalar
records. There is no conversion to a numerical array for each interactive round.

Build and validate the game specification once. Pass its immutable reference
within the process, keep pending actions private, and materialize one completed
record per successful transition. Avoid redundant score calculation, repeated
whole-history snapshots, and serialization on the in-process path.

### 7.2 Instrumentation before expansion

After the playable application exists, add measurement before the learning bridge,
training code, or further policy implementations. Preserve separate timings for:

- Configuration, imports, assembly, and startup.
- Policy decision time, separated from human input waiting.
- Environment transition and reward evaluation.
- History append and bounded retrieval.
- Feedback delivery, including any policy-owned update time.
- Rendering/formatting and terminal output.
- End-to-end round latency, session throughput, and retained history growth.

The reusable `game-benchmarks` package uses `pyperf>=2.11,<3` for performance
experiments. pyperf owns worker processes, loop calibration, warmups, measured
values, result serialization, statistics, and comparisons. The engine, policies,
and console application do not acquire that dependency. The public
`matrix-benchmark` command remains a Pydantic Settings / `CliApp` interface. It
maps optional native controls and a compact validated workload job to the
app-owned `rock_paper_scissors.benchmarks.worker` module, which uses pyperf's official `Runner`.
The native worker parser is a framework implementation boundary.

`headless_plain` and `headless_callbacks` each time fresh assembly, a complete
deterministic session with full-session in-memory history and no-output
rendering, and one bounded history-tail query. The callback variant validates
required operation counts and rejects game, observer, and timing-sink failures.
`console_callbacks` configures and builds the normal console application, runs
all requested rounds with scripted `StringIO` input and discarded output, and
validates callback telemetry. It uses the playable three-choice game; the
headless catalogue size remains independently configurable. `startup` uses
native `bench_command` to launch a fresh interpreter whose probe calls
`GameApplication.configure` and `GameApplication.build`.

Native pyperf JSON is the timing artifact, consumed directly by pyperf `show`,
`stats`, `check`, and `compare_to`. It carries source/workload metadata. There is
no local repeated-sample loop, median, ratio, or wrapper report format.
`--repeats` is removed; `--processes` selects pyperf worker runs with different
semantics. Existing output paths are refused, and failed or interrupted suites
may leave partial native results. Only a successful command establishes a
complete suite; the application preserves the framework's lifecycle semantics.

`matrix-diagnose` is the separate diagnostic boundary. Its JSON contains
source/workload metadata, callback operation statistics, and history-memory
points; it contains no repeated throughput samples or comparison. Optional
`--profile` writes a standard cProfile binary using `dump_stats`, readable by
`pstats`. Profile bundles, publication manifests, and text mirrors are removed.
`matrix-profile-play` keeps its interactive callback report, including human
waiting, separate from the benchmark suite.

Callback clocks use standard-library wall and process CPU timing. Exact full-run
aggregates and bounded recent samples provide attribution without retaining all
events; a bounded recent p99 is not a full-run percentile. `tracemalloc` reports
Python allocation retention and peaks, not process RSS or all native allocations.
Profiling and allocation tracing do not run in the throughput suite. Measurement
observes the typed lifecycle callback interface without adding instrumentation
branches to the domain environment.

Preserve comparable Python/tool versions, machine conditions, seed, choices,
rounds, history window, rendering/storage setup, and pyperf configuration when
comparing revisions. Native distributions describe the registered operation;
callback operation statistics answer a separate diagnostic question. Tiny
one-process, one-value, one-loop, zero-warmup smoke runs establish correctness
only. Real performance runs should calibrate. Keep timing assertions out of
ordinary tests, where scheduling noise would make them flaky.

No numerical acceptance budgets are set, and no performance SLO is claimed. The
retained Phase 1 custom-schema reports identify historical source fingerprints;
they are not current results or convertible pyperf evidence. An optimization
decision preserves that historical interpretation. Current comparisons require
new native results. See the [benchmark guide](benchmarks/README.md) for commands,
artifact boundaries, and limitations.

### 7.3 Conditional optimization sequence

1. Establish correctness and record the unoptimized baseline.
2. Profile a representative workload and identify a material budget miss.
3. Address avoidable allocation, copying, repeated validation, or excessive I/O.
4. Re-run correctness tests and the same benchmark against the baseline.
5. Introduce a numerical backend only if the remaining hotspot justifies its
   dependency, startup, packaging, and maintenance cost.
6. Keep or reject the change based on measured improvement and preserved semantics.

If no material budget miss is established, record the decision to retain the
baseline without a numerical dependency. Claim budget compliance only against
explicitly defined targets. The [Phase 1 decision](benchmarks/optimization.md)
records the initial no-target baseline review.
Baseline results should be retained so later policies and integrations can be
compared against the same engine workload.

### 7.4 Possible later numerical backend

NumPy is a candidate for batches of independent transitions, expected-reward
calculations over many probability vectors, and trajectory preprocessing. Its
array operations can move numerical loops into compiled code; broadcasting can
also create expensive intermediate results. Treat this as a workload-dependent
option. [NumPy broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html).

A batch backend has an explicit contract and named implementation rather than a
vectorized flag on the scalar environment. Typed wrappers validate array dtype,
shape, catalogue compatibility, and ownership at boundaries. For batch size `B`
and choice count `C`, actions can have shape `(B, 2)`, rewards `(B, 2)`, and
opponent probabilities `(B, C)`. Expected rewards can be computed as `P @ M.T`.
[NumPy matrix multiplication](https://numpy.org/doc/stable/reference/generated/numpy.matmul.html).

Mutable scratch buffers stay private to their numerical owner. Public snapshots
and stored records cannot alias buffers that will be overwritten by a later step.
NumPy views may share storage and advanced indexing may allocate copies, so a
read-only wrapper is not a substitute for ownership analysis.
[NumPy copies and views](https://numpy.org/doc/stable/user/basics.copies.html).

Batch conversion occurs at a collection or model boundary, not once per scalar
field per round. CPU tensor conversion can sometimes share array storage, which
requires compatible lifetime and mutation rules; device transfer is a separate
cost. [PyTorch array conversion](https://docs.pytorch.org/docs/2.15/generated/torch.from_numpy.html).

If implemented, the backend is optional and imported only when selected. Compare
its results with the scalar reference implementation, including edge cases and
randomized catalogues. Do not assume a scalar NumPy lookup will outperform a
tuple lookup, or that binary RPC will improve a model-dominated workload.

## 8. Package layout

Use a uv workspace. Each project below has its own `pyproject.toml`, `src/`, and
dedicated `tests/`. Repeated metadata files and `__init__.py` files are omitted.
The tree includes current modules and planned later-stage packages, marked below.
Create planned modules when their implementation stage begins.

```text
workspace/
|-- pyproject.toml
|-- uv.lock
|-- .pre-commit-config.yaml
|-- architecture.md
|-- packages/
|   |-- game-engine/
|   |   |-- src/game_engine/
|   |   |   |-- contracts/
|   |   |   |   |-- environments/base.py
|   |   |   |   |-- observations/base.py
|   |   |   |   |-- policies/base.py
|   |   |   |   |-- policies/builders/base.py
|   |   |   |   |-- participants/base.py
|   |   |   |   |-- feedback/base.py
|   |   |   |   |-- history/base.py
|   |   |   |   |-- rendering/base.py
|   |   |   |   |-- sessions/base.py
|   |   |   |   |-- lifecycle/base.py
|   |   |   |   |-- measurement/base.py
|   |   |   |   |-- callbacks/base.py
|   |   |   |   |-- middleware/base.py
|   |   |   |   |-- middleware/models.py
|   |   |   |   `-- communication/
|   |   |   |       |-- clients/base.py
|   |   |   |       |-- codecs/base.py
|   |   |   |       `-- channels/base.py
|   |   |   |-- domain/
|   |   |   |   |-- boundaries.py
|   |   |   |   |-- choices.py
|   |   |   |   |-- decisions.py
|   |   |   |   |-- errors.py
|   |   |   |   |-- feedback.py
|   |   |   |   |-- identities.py
|   |   |   |   |-- outcomes.py
|   |   |   |   |-- players.py
|   |   |   |   |-- rewards.py
|   |   |   |   |-- specification.py
|   |   |   |   |-- state.py
|   |   |   |   |-- transitions.py
|   |   |   |   `-- validation.py
|   |   |   |-- rules/
|   |   |   |   |-- base.py
|   |   |   |   `-- zero_sum_matrix.py
|   |   |   |-- environments/matrix.py
|   |   |   |-- runtime/
|   |   |   |   |-- finalization.py
|   |   |   |   |-- operations.py
|   |   |   |   |-- ownership.py
|   |   |   |   |-- results.py
|   |   |   |   |-- runner.py
|   |   |   |   |-- session.py
|   |   |   |   `-- state.py
|   |   |   |-- callbacks/
|   |   |   |   |-- combined.py
|   |   |   |   |-- diagnostics.py
|   |   |   |   |-- dispatcher.py
|   |   |   |   |-- errors.py
|   |   |   |   |-- events.py
|   |   |   |   |-- logging.py
|   |   |   |   `-- null.py
|   |   |   |-- middleware/
|   |   |   |   |-- callbacks.py
|   |   |   |   `-- noop.py
|   |   |   |-- participants/ai.py
|   |   |   |-- history/memory.py
|   |   |   |-- rendering/null.py
|   |   |   |-- measurement/
|   |   |   |   |-- aggregates.py
|   |   |   |   |-- base.py
|   |   |   |   |-- callback.py
|   |   |   |   |-- clock.py
|   |   |   |   |-- labels.py
|   |   |   |   |-- operation_labeler.py
|   |   |   |   |-- samples.py
|   |   |   |   |-- session.py
|   |   |   |   `-- timing.py
|   |   |   `-- adapters/                     # Planned external-policy stage
|   |   |       |-- policies/remote.py
|   |   |       `-- communication/
|   |   |           |-- json_rpc_client.py
|   |   |           |-- json_codec.py
|   |   |           |-- stdio_channel.py
|   |   |           |-- process.py
|   |   |           `-- policy_host.py
|   |   `-- tests/
|   |-- policy-support/
|   |   |-- src/policy_support/                # Shared lifecycle and response primitives
|   |   |   |-- base.py
|   |   |   |-- builders/base.py
|   |   |   |-- memory/                       # Abstract cumulative/windowed state
|   |   |   |-- settings/                     # Optional configuration base
|   |   |   |-- tabular/                      # Framework-free contracts/encoding
|   |   |   |   |-- allocation/               # Explicit optional terminal row
|   |   |   |   |-- contracts/base.py
|   |   |   |   |-- encoding/base.py
|   |   |   |   |-- encoding/joint_history.py
|   |   |   |   |-- cardinality.py
|   |   |   |   |-- history.py
|   |   |   |   |-- identities.py
|   |   |   |   |-- limits.py
|   |   |   |   |-- metadata.py
|   |   |   |   |-- models.py
|   |   |   |   |-- objective.py
|   |   |   |   |-- precision.py
|   |   |   |   |-- shape.py
|   |   |   |   `-- space.py
|   |   |   |-- response.py
|   |   |   |-- sample.py
|   |   |   `-- validation.py
|   |   `-- tests/
|   |-- integrations/                             # Optional implemented T1 bridge
|   |   |-- game-pettingzoo/
|   |   |   |-- src/game_pettingzoo/
|   |   |   |   |-- environment.py
|   |   |   |   |-- lifecycle.py
|   |   |   |   |-- players.py
|   |   |   |   `-- spaces.py
|   |   |   `-- tests/
|   |   `-- game-skrl/
|   |       |-- src/game_skrl/
|   |       |   |-- base.py
|   |       |   |-- assembly.py                   # Assemble stock PettingZooWrapper
|   |       |   |-- environment.py                # Validated typed collection
|   |       |   |-- preflight.py
|   |       |   |-- reset.py
|   |       |   `-- validation.py
|   |       `-- tests/
|   |-- policy-training/                     # T5 experiment application
|   |   |-- pyproject.toml
|   |   |-- README.md
|   |   |-- src/policy_training/
|   |   |   |-- actors/                      # Typed learner/policy delivery
|   |   |   |-- plans/                       # Reconstructed opponents or self-play
|   |   |   |-- settings/                    # Learners, opponents, experiments, commands
|   |   |   |-- collection.py
|   |   |   |-- experiment.py
|   |   |   |-- checkpoints.py
|   |   |   |-- evaluation.py
|   |   |   |-- diagnostics.py
|   |   |   |-- benchmark_worker.py
|   |   |   `-- cli.py
|   |   `-- tests/
|   |-- next-move-training/                  # Later Phase 2B, not implemented
|   |   `-- src/next_move_training/
|   |-- skrl-policy-support/                  # Optional implemented T2 backend
|   |   |-- src/skrl_policy_support/
|   |   |   |-- base.py
|   |   |   |-- sarsa.py
|   |   |   |-- q_learning.py
|   |   |   |-- algorithms/                  # Named update/handoff adapters
|   |   |   |   |-- sarsa.py
|   |   |   |   `-- q_learning.py
|   |   |   |-- backend.py
|   |   |   |-- lifecycle.py
|   |   |   |-- model.py
|   |   |   |-- parameters.py
|   |   |   |-- library.py
|   |   |   `-- snapshots.py
|   |   `-- tests/
|   `-- policies/
|       |-- random-policy/
|       |   `-- src/random_policy/
|       |       |-- policy.py
|       |       |-- builder.py
|       |       `-- settings.py
|       |-- fixed-policy/
|       |   `-- src/fixed_policy/
|       |       |-- policy.py
|       |       |-- builder.py
|       |       `-- settings.py
|       |-- mirror-last-policy/               # Each project has policy.py,
|       |-- counter-last-policy/              # builder.py, settings.py,
|       |-- win-stay-lose-counter-policy/      # package metadata, and tests
|       |-- imitate-winner-policy/
|       |-- cumulative-frequency-policy/
|       |-- windowed-frequency-policy/
|       |-- recency-weighted-policy/
|       |-- outcome-conditioned-policy/
|       |-- transition-response-policy/
|       |-- context-matching-policy/
|       |-- sarsa-policy/                     # Implemented; independent project and tests
|       |   |-- src/sarsa_policy/
|       |   |   |-- policy.py
|       |   |   |-- builder.py
|       |   |   `-- settings.py
|       |   `-- tests/
|       |-- q-learning-policy/                # Implemented; same source/settings/test layout
|       |-- README.md                          # Policy catalogue and progression
|       `-- next-move-policy/                  # Planned prediction stage
|           `-- src/next_move_policy/
|               |-- policy.py
|               |-- model.py
|               |-- encoding.py
|               |-- artifacts.py
|               |-- selection/
|               |   |-- base.py
|               |   `-- expected_reward.py
|               `-- learning/
|                   |-- base.py
|                   `-- supervised.py
|-- packages/game-cli/                       # Reusable typed matrix console library
|   |-- src/game_cli/
|   |   |-- definition.py, application.py, construction.py
|   |   |-- commands/play.py, settings.py, configuration/
|   |   |-- labels/, parsing/, participants/, callbacks/
|   |   |-- views/                            # Generic contracts and plain views
|   |   `-- tui/                              # Optional widget views and worker bridge
|   `-- tests/
|-- packages/game-benchmarks/                # Generic headless workloads and machinery
|   |-- src/game_benchmarks/
|   |   |-- profiles/base.py, registration.py, execution.py
|   |   |-- headless.py, telemetry.py, diagnostics.py
|   |   `-- worker.py
|   `-- tests/
|-- packages/dataset-support/                # Shared typed dataset mechanics
|-- packages/datasets/                       # Independent provider/loader projects
|-- apps/rock-paper-scissors/
|   |-- src/rock_paper_scissors/
|   |   |-- game.py, definition.py, settings.py, commands.py
|   |   |-- application.py, cli.py, tui.py
|   |   `-- benchmarks/                       # Console/startup profiles and composed suite
|   |-- game-definition/                     # Shared lightweight game definition
|   |-- policy-support/                      # Shared game schemas/compatibility
|   |-- policies/                            # One project per concrete learned policy
|   |   |-- sarsa-policy/                     # Inference settings and optional training
|   |   `-- q-learning-policy/                # Same shape, Q-learning ownership
|   |-- datasets/                            # Independent mirrored specializations
|   `-- tests/
|-- benchmarks/
|   |-- README.md
|   |-- optimization.md
|   `-- reports/
|-- docs/tabular-implementation-plan.md        # Accepted decisions and issue/test gates
`-- tests/policy_tests/                       # Cross-policy contracts and trajectory fixtures
    `-- integration/
```

Keep benchmark workload implementations as thin drivers of typed components.
Public command settings use Pydantic Settings and `CliApp`; the internal pyperf
`Runner` owns its worker protocol. Native pyperf results and separate diagnostic
JSON identify their workload and source. Standard cProfile binaries are optional
diagnostic outputs. Generated evidence and model artifacts receive deliberate
output locations.

## 9. Architectural decision rationale

| Decision | Benefit | Cost or alternative | Revisit when |
|---|---|---|---|
| Core environment independent of learning frameworks | Reusable game semantics and lightweight gameplay | Maintain an explicit bridge | A real consumer cannot be served by the current contract |
| Public contracts inside engine | One stable API and distribution | Policy consumers depend on that distribution | Independent SDK release or deployment needs justify extraction |
| Separate CLI application | Clear terminal and assembly ownership | Additional workspace project | Distribution requirements materially change |
| IPC adapter inside engine | External policies are an engine capability | Keep transport modules isolated and optional | A separately reusable transport library earns independent packaging |
| Matrix rules | Declarative finite-choice rewards | Dense quadratic storage and validation | Large sparse action spaces appear |
| Fresh in-memory history | Simple lifecycle and reproducible behaviour | No cross-process-lifetime persistence | Durable session restoration is required |
| Standard-library scalar core | Small mandatory dependency surface and simple reference semantics | Own Python loop overhead | Benchmarks demonstrate a material hotspot |
| Instrument before optimization and expansion | Establish attribution and a reproducible baseline | Add measurement fixtures and reports | Continue using the same process for later regressions |
| Native pyperf benchmark lifecycle | Delegate calibration, workers, statistics, JSON, and comparisons to one maintained framework | Optional benchmark-application dependency; keep callback/memory/profile diagnostics separate | A real workload cannot be represented through pyperf's native contracts |
| PettingZoo-to-skrl path | Standard simultaneous-action boundary plus a maintained stock tensor wrapper | Two thin adapter layers and explicit per-player learner composition | A selected backend cannot represent a concrete workload |
| skrl tabular agents | Reuse SARSA and Q-learning updates, table models and exploration facilities | Optional Torch dependency, typed adaptation, action/RNG correctness gates | A required algorithm is absent or a version fails validated semantics |
| Fixed-history state tables | Declared finite domain and explicit memory bound | Context count grows exponentially with history length and may hide older opponent state | The measured state space needs approximation |
| Continuing discounted objective | Reuse learned values across bounded collection segments | Distinguish cutoff from true terminal and retain final observations | A finite-match or different return objective is explicitly selected |
| Model encoder in policy library | Training and inference share feature definitions | Manage model/schema compatibility | Additional policy families require reusable encoding packages |
| Tabular learners before supervised neural prediction | Establish value updates, boundaries and artifact lifecycle on enumerable state spaces | Additional staged integration and validation | The user changes learning priorities |

These are design choices under the current workload, not claims that one RPC stack
or numerical library is universally fastest. Keep alternatives and the evidence
for changing a decision with the associated implementation milestone.

## 10. Implementation stages and verification gates

Stages 0Ã¢â‚¬â€œ5 describe the completed application/performance foundation. The
deterministic policy progression is also implemented in the existing review
history. The next sequence is Phase 2A's finite-state skrl integration, followed
by the planned Phase 2B supervised predictor. The
[implementation plan](docs/tabular-implementation-plan.md) is the detailed stage,
dependency and review checklist. No tabular implementation is part of this
architecture update.

| Stage | Deliverable | Required tests and evidence |
|---|---|---|
| [0 - Contracts and workspace](https://github.com/suvalaki/python-tic-tac-toe/issues/1) | Base domain contracts, generic interfaces, lifecycle variants, workspace configuration, and minimal communication contracts | Positive and negative static-type fixtures; data invariant tests; import boundaries; verify configured quality checks and installed hooks |
| [1 - Engine](https://github.com/suvalaki/python-tic-tac-toe/issues/2) | Scalar matrix rules, environment, runtime, and fresh in-memory history; scripted test participants | Matrix validation and different catalogue sizes; rewards and score consistency; hidden-choice isolation; exact round budgets; cancellation before commitment; ordered records and fresh sessions |
| [2 - Built-in policies](https://github.com/suvalaki/python-tic-tac-toe/issues/3) | Separate random and fixed libraries and AI participant composition | Catalogue compatibility; invalid fixed selection; valid random outputs; independent reproducible random streams; complete matches using declared contracts |
| [3 - Playable console application](https://github.com/suvalaki/python-tic-tac-toe/issues/4) | Pydantic Settings commands, component assembly, human participant, and renderer | End-to-end terminal sessions; settings validation; invalid-input retry; EOF and interruption; round counts, presentation, results, and exit behaviour |
| [4 - Instrument and measure](https://github.com/suvalaki/python-tic-tac-toe/issues/5) | Typed timing/measurement components, headless workloads, baseline reports, and recorded budget status | Timing aggregation correctness; measurement preserves actions/results; bounded sample retention; native pyperf comparison of plain/callback assemblies; separate CPU/wall operation diagnostics and history-memory measurements |
| [5 - Optimize if required](https://github.com/suvalaki/python-tic-tac-toe/issues/6) | Evidence-backed correction of a measured budget miss, or a recorded decision to retain the baseline | Full behavioural regression checks; differential comparison with scalar reference; same-workload before/after reports; account for dependency, startup, memory, and packaged-size cost |
| [T0 - Finite-state contracts](https://github.com/suvalaki/python-tic-tac-toe/issues/33) | Implemented: framework-free state/history and learner contracts; factual final-round delivery | Encoder uniqueness/cardinality/startup; size bounds; typing; player perspectives; terminal, cutoff and failed-delivery behavior; clean contract validator |
| [T1 - PettingZoo-to-skrl bridge](https://github.com/suvalaki/python-tic-tac-toe/issues/7) | Implemented: standard Parallel API followed by the existing skrl wrapper | Conformance, direct/wrapped equivalence, stable spaces, final observations/flags, reset, seeds, tensor dtype/shape and platform isolation; clean integration validator |
| [T2 - skrl learner adapters](https://github.com/suvalaki/python-tic-tac-toe/issues/34) | Implemented: shared backend adaptation, prepared-action protocol and owned RNG | Hand-calculated targets; exploratory SARSA action reuse; repeated requests; independent streams; state lifetime; failures and snapshots; clean algorithm validator |
| [T3 - SARSA policy](https://github.com/suvalaki/python-tic-tac-toe/issues/35) | Implemented: independent sarsa-policy project and CLI composition | Settings/builders, both players, table/context retention, adaptive/frozen behavior, cancellation, invalid config and wheels; clean policy validator |
| [T4 - Q-learning policy](https://github.com/suvalaki/python-tic-tac-toe/issues/36) | Implemented: independent q-learning-policy project and CLI composition | Maximum versus sampled target, gamma=0 baseline, terminal/cutoff semantics, reset/retention, complete CLI sessions and isolation; clean policy validator |
| [T5 - Training and artifacts](https://github.com/suvalaki/python-tic-tac-toe/issues/37) | Separate experiment application, portable tables, safe resume and evaluation | Train/export/reload/play; incompatible/non-finite artifacts; complete owned-state resume; frozen evaluation; seed reproducibility; measurements; clean end-to-end validator |
| [Phase 2B - Predictor](https://github.com/suvalaki/python-tic-tac-toe/issues/8) | Later separate supervised predictor/training projects | Feature/label alignment, chronological split, schema compatibility, player-relative reward selection, artifact reload, held-out evaluation and gameplay; clean validator |

Stage 5 is conditional. Review the baseline and any defined workload budgets;
record a no-change decision when no material miss is established. The initial
baseline has no numerical targets and makes no budget-compliance claim.
At T5 and the later neural stage, repeat the stage-4 workload to attribute
inference, encoding, update and collection costs separately from the engine baseline.

### 10.1 Common completion gate

Each stage passes its focused pytest tests and applicable configured checks before
the next implementation stage. Tests live in dedicated `tests/` directories and
exercise invariants and public behaviour rather than duplicating implementation.
Each step also receives a fresh read-only validator subagent review against its
issue and architecture, with findings fixed and affected checks/review repeated
before the next step. Use issue-linked `codex/` branches and reviewable stacked
PRs; update acceptance evidence and coverage reports without automatically merging.

The workspace configures Ruff formatting/linting, ty, Bandit,
pytest, Radon reporting, and a Xenon complexity gate. Preserve and adapt those
source scopes for the workspace. The existing complexity limits are grade B per
block/module and grade A on average. Verify installed commit hooks during stage 0.
Run project commands through the uv-managed environment.

Track branch coverage to identify missing behaviours, especially cancellation,
invalid actions, optional feedback, adapter conversions, and failed operations.
Pytest collects it through the development-only pytest-cov plugin using the shared
workspace configuration. Local checks and commit hooks print the report and write
XML and JSON reports; CI retains them per operating system for 30 days. No minimum
coverage percentage is currently imposed. Isolation and static-check subprocesses
remain uninstrumented, so distinguish their import-only declarations from executed
domain behaviour when interpreting coverage.
Hadolint applies if Dockerfiles are introduced; the current design does not
require them. Report the checks actually run, failures, and any unavailable checks
with each implementation milestone.

### 10.2 Follow-on milestones

After the first trained in-process policy, implement
[external-policy hosting and IPC](https://github.com/suvalaki/python-tic-tac-toe/issues/9)
if needed. Test schema round trips, compatibility negotiation, framing,
malformed and oversized messages, stale responses, process exit, deadlines,
feedback ordering, diagnostic draining, and cleanup. Changing a wire protocol
requires compatible endpoints even though the engine's policy interface stays
unchanged.

[Additional data-driven policies](https://github.com/suvalaki/python-tic-tac-toe/issues/10),
restored histories, recurrent models, and
independently hosted services follow as separate implementations. Preserve the
measurement baseline and add representative workload evidence before expanding
their runtime or dependency footprint.


### Dataset implementation refinement

Dataset providers produce typed histories through the engine storage contracts.
Each provider/loader is an independent project under `packages/datasets`; shared
contracts and in-memory reader mechanics live at `packages/dataset-support`.
The stock loader reuses yfinance in its own selected distribution; generic
transforms and the engine import no downloader or DataFrame framework. Persistent
caching belongs to later storage strategies such as Postgres or PyArrow/Hugging
Face, rather than provider-local cache implementations. The
[dataset architecture](docs/datasets-architecture.md) records the typed boundaries,
required explicit settings and stages #48 through #51.

Dataset stages D1-D4 now include independently packaged fixed/random histories,
validated matrix trajectories, generic stock classification and an isolated
yfinance loader. Training-owned action snapshots/cursors feed the existing
collector; the engine and policy support own no dataset selection or second
update path. Shared support is `packages/dataset-support`. See
[dataset training](docs/dataset-training.md) for causal partitions, commitment,
checkpoint resume, explicit joint-action projection and command boundaries.

### Concrete policy training ownership

The game CLI imports no training module and owns no training scripts. Each
concrete learned policy under apps/rock-paper-scissors/policies owns its settings,
optional trainer configuration and entry points. Shared RPS schemas live in the
sibling policy-support package; shared game definitions have their own engine-only
project. Generic collectors, checkpoints and evaluation stay in packages/policy-training.
No update/reward algorithm is duplicated. Named resume validates policy ownership
before work; mixed legacy aliases remain compatibility adapters outside the CLI.
See [the ownership guide](docs/policy-training-ownership.md).
