# Game engine architecture

Status: Phase 1 is implemented: contracts, scalar environment/runtime/history,
random/fixed policies, console application, instrumentation, performance evidence,
and a recorded decision to retain the scalar baseline. The
[deterministic policy catalogue](packages/policies/README.md) adds ten strategies
through the existing decision and feedback boundaries. Phase 2 learning integration
and prediction remain planned. The target layout below
is introduced incrementally.

Implementation tracking: [roadmap](https://github.com/suvalaki/python-tic-tac-toe/issues/11)
and [step 0](https://github.com/suvalaki/python-tic-tac-toe/issues/1). The
[native pyperf benchmark migration](https://github.com/suvalaki/python-tic-tac-toe/issues/23)
follows the [shared callback implementation](https://github.com/suvalaki/python-tic-tac-toe/issues/21)
in the review stack.

## 1. Architectural boundaries

The game engine is a reusable library for simultaneous decisions over a finite
choice catalogue. It contains the environment, orchestration, public contracts,
history abstraction, and adapters for communicating with policies.

The console application, concrete policy libraries, learning integration, and
training application are separate workspace projects. The console application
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
            Predictor["Neural policy, model, encoder - later"]
        end
    end
    subgraph External["External policy process - later"]
        Host["Policy host"]
        Hosted["Policy and private state"]
    end
    subgraph Learning["Learning application - separate execution"]
        Training["Collector, dataset, trainer"]
        Bridge["PettingZoo bridge"]
        Artifact["Model artifact and metadata"]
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
    PolicyAPI --> Predictor
    PolicyAPI --> Remote
    Remote --> Channel
    Channel <-->|"Local IPC"| Host
    Host --> Hosted
    Training --> Bridge
    Bridge --> Environment
    Training -. shared model definitions .-> Predictor
    Training --> Artifact
    Artifact -. loaded by .-> Predictor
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
| Training application | Collection, datasets, optimization schedules, evaluation, and artifacts | Bridge and reusable model-policy components |

Reward calculation and canonical score updates belong to the environment. The
runtime reports those results rather than independently maintaining another score.
Operational diagnostics are separate from replayable domain history.

### 1.3 Library dependencies

```mermaid
flowchart LR
    CLI["Console application"] --> Engine["Game engine public API"]
    CLI --> Random["Random policy"]
    CLI --> Fixed["Fixed policy"]
    CLI --> Histories["Ten independent history-policy libraries"]
    Histories --> Support["Shared policy support library"]
    Histories --> Engine
    Support --> Engine
    Random --> Engine
    Fixed --> Engine
    Bridge["PettingZoo bridge"] --> Engine
    Bridge --> PZ["PettingZoo dependency"]
    Training["Training application"] --> Bridge
    Training --> Neural["Next-move policy library"]
    Neural --> Engine
    Neural --> Torch["PyTorch dependency"]
```

The engine does not import concrete policy libraries or the console application.
Application assembly chooses implementations. The engine core imports neither
PettingZoo nor PyTorch nor NumPy. Optional dependencies are scoped to the package
or extra that needs them, with no eager optional imports from the engine root.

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

The CLI is a separate installable application package. It imports the engine and
selected policy libraries, constructs concrete components, and injects them into
the runtime. The engine never imports the CLI or discovers concrete policies
through its own implementation modules.

Use Pydantic Settings and `CliApp` with composed, precisely typed settings. Each
command has its own settings model. The initial play command supplies a positive
round budget, a random or fixed opponent configuration, the required fixed choice,
and an optional reproducibility seed. The initial catalogue is a supplied game
specification; custom specification loading can extend that boundary later.

The canonical `PlayCommand` has one `opponent` field: a supported policy-settings
instance. `PlayArguments` is the terminal adapter for the named `random` / `fixed`
subcommands and creates that command without constructing a policy. Each policy
package owns its generic settings model and builder. Shared builder contracts
live in the engine and preserve the catalogue/action relationship. Policy-specific
seeds override the session fallback; the CLI supplies match settings and consumes
the selected model's factory capability.

Validated settings and command values are frozen so mutation cannot bypass their
invariants. Terminal diagnostics and flushing are best effort on broken or closed
streams, preserving the intended error exit code. Real failed standard output
descriptors are detached during shutdown to avoid a second interpreter flush error;
healthy and injected streams remain untouched.

Random and fixed configurations have distinct named types and factories. Closed
identities can be selected through enums or literals; behaviour is provided by
the assembled strategy object. Independent random streams prevent unintentionally
coupling different participants. Reproducibility is scoped to a recorded backend
and version, not promised across unrelated random-number implementations.

The human console participant is an implementation of the participant contract.
It reads terminal input through injected input facilities. Its renderer handles
prompts, validation feedback, and results. Raw text does not cross into the
environment. Training applications have their own settings and entry points.

## 5. Policies, learning, and framework integration

### 5.1 In-process policies

The [independent policy libraries](packages/policies/README.md) add reactive rules,
empirical frequency responses, conditional responses, and bounded joint-context
matching. Its generic matrix-specific builder preserves the combined decision
and feedback capability through shared primitives in `packages/policy-support`.
Every policy has its own project, source, builder, settings, and tests directly
under `packages/policies`. The CLI explicitly registers each receiver at assembly;
no concrete policy dependency or learning code is added to the engine. A literal
settings discriminator preserves opponent identity across command serialization.
Policy inference remains standard-library-only, with optional Pydantic Settings
configuration. The catalogue specifies cold starts, tie-breaking, memory bounds,
player-relative payoffs, and the later progression to finite-state value methods
and approximators.

The first policy libraries implement random selection and fixed selection. They
use direct typed calls. A fixed policy validates catalogue compatibility during
assembly. A random policy consumes the declared choices and an injected random
generator rather than assuming a particular catalogue size.

Inference and builder modules require only the engine and standard library.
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

### 5.2 PettingZoo bridge

The integration package exposes the existing environment through the PettingZoo
Parallel API. The API supports joint actions and per-player observations and
rewards, making it a suitable standard boundary for simultaneous interactions.
[PettingZoo Parallel API](https://pettingzoo.farama.org/api/parallel/).

Training code targets that standard interface. TorchRL and RLlib supply bridges
for PettingZoo environments, allowing the same environment integration to serve
several learning frameworks. [TorchRL wrapper](https://docs.pytorch.org/rl/stable/reference/generated/torchrl.envs.PettingZooWrapper.html),
[RLlib integration](https://docs.ray.io/en/latest/rllib/multi-agent-envs.html).

The adapter owns the conversion to framework-facing action/observation spaces,
player mappings, reset behaviour, and episode flags. Its numerical dependencies
remain outside the lightweight core. It does not select a learning algorithm or
automatically construct model features.

For a single-agent framework, a separate wrapper can supply an opponent and expose
one learner's view. The standard Gymnasium environment interface is single-agent.
[Gymnasium environment API](https://gymnasium.farama.org/api/env/).

### 5.3 Initial neural predictor

The first learning objective is supervised prediction of the opponent's next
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

### 5.4 Collection, training, and deployment sequence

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

Plain PyTorch is the initial neural toolkit. A later RL objective can use TorchRL
or another compatible training framework through the same integration boundary.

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

The optional `game-benchmarks` application uses `pyperf>=2.11,<3` for performance
experiments. pyperf owns worker processes, loop calibration, warmups, measured
values, result serialization, statistics, and comparisons. The engine, policies,
and console application do not acquire that dependency. The public
`matrix-benchmark` command remains a Pydantic Settings / `CliApp` interface. It
maps optional native controls and a compact validated workload job to the
internal `game_benchmarks.worker` module, which uses pyperf's official `Runner`.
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
|   |   |   |-- response.py
|   |   |   |-- sample.py
|   |   |   `-- validation.py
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
|-- apps/
|   |-- game-cli/
|   |   `-- src/game_cli/
|   |       |-- __main__.py
|   |       |-- application.py
|   |       |-- cli.py
|   |       |-- settings.py
|   |       |-- assembly.py
|   |       |-- construction.py
|   |       |-- game.py
|   |       |-- terminal.py
|   |       |-- contracts/base.py
|   |       |-- commands/
|   |       |   |-- base.py
|   |       |   `-- play.py
|   |       |-- callbacks/
|   |       |   |-- events.py
|   |       |   |-- input.py
|   |       |   |-- output.py
|   |       |   |-- presentation.py
|   |       |   `-- scopes.py
|   |       |-- parsing/
|   |       |   |-- base.py
|   |       |   |-- gesture.py
|   |       |   |-- observed.py
|   |       |   `-- results.py
|   |       |-- participants/human_console.py
|   |       `-- rendering/plain.py
|   `-- game-benchmarks/
|       `-- src/game_benchmarks/
|           |-- application.py
|           |-- cli.py
|           |-- console_labels.py
|           |-- diagnostics.py
|           |-- errors.py
|           |-- execution.py
|           |-- headless.py
|           |-- history_growth.py
|           |-- interactive.py
|           |-- job.py
|           |-- json_output.py
|           |-- observed.py
|           |-- profiling.py
|           |-- reporting.py
|           |-- settings.py
|           |-- schemas.py
|           |-- startup_probe.py
|           |-- telemetry.py
|           |-- validation.py
|           |-- worker.py
|           `-- workloads/
|               |-- base.py
|               |-- console.py
|               |-- observed.py
|               `-- plain.py
|-- integrations/                             # Planned learning bridge
|   `-- game-pettingzoo/
|       `-- src/game_pettingzoo/
|           |-- environment.py
|           `-- settings.py
|-- training/                                 # Planned prediction stage
|   `-- next-move-training/
|       `-- src/next_move_training/
|           |-- __main__.py
|           |-- settings.py
|           |-- assembly.py
|           |-- trajectories.py
|           |-- datasets.py
|           |-- trainer.py
|           `-- evaluation.py
|-- benchmarks/
|   |-- README.md
|   |-- optimization.md
|   `-- reports/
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
| PettingZoo learning bridge | Standard multi-agent environment interface across tools | Adapter conversion and conformance work; optional numerical dependencies | Another concrete API adds demonstrable value |
| Model encoder in policy library | Training and inference share feature definitions | Manage model/schema compatibility | Additional policy families require reusable encoding packages |
| Supervised next-move predictor first | Direct labels and bounded first learning milestone | Own dataset and evaluation pipeline | The objective requires learning longer-term action effects |

These are design choices under the current workload, not claims that one RPC stack
or numerical library is universally fastest. Keep alternatives and the evidence
for changing a decision with the associated implementation milestone.

## 10. Implementation stages and verification gates

The sequence below inserts instrumentation and conditional optimization after the
playable application, before the learning bridge, training, or additional policies.
The two built-in policies remain part of the initial playable baseline.

| Stage | Deliverable | Required tests and evidence |
|---|---|---|
| [0 - Contracts and workspace](https://github.com/suvalaki/python-tic-tac-toe/issues/1) | Base domain contracts, generic interfaces, lifecycle variants, workspace configuration, and minimal communication contracts | Positive and negative static-type fixtures; data invariant tests; import boundaries; verify configured quality checks and installed hooks |
| [1 - Engine](https://github.com/suvalaki/python-tic-tac-toe/issues/2) | Scalar matrix rules, environment, runtime, and fresh in-memory history; scripted test participants | Matrix validation and different catalogue sizes; rewards and score consistency; hidden-choice isolation; exact round budgets; cancellation before commitment; ordered records and fresh sessions |
| [2 - Built-in policies](https://github.com/suvalaki/python-tic-tac-toe/issues/3) | Separate random and fixed libraries and AI participant composition | Catalogue compatibility; invalid fixed selection; valid random outputs; independent reproducible random streams; complete matches using declared contracts |
| [3 - Playable console application](https://github.com/suvalaki/python-tic-tac-toe/issues/4) | Pydantic Settings commands, component assembly, human participant, and renderer | End-to-end terminal sessions; settings validation; invalid-input retry; EOF and interruption; round counts, presentation, results, and exit behaviour |
| [4 - Instrument and measure](https://github.com/suvalaki/python-tic-tac-toe/issues/5) | Typed timing/measurement components, headless workloads, baseline reports, and recorded budget status | Timing aggregation correctness; measurement preserves actions/results; bounded sample retention; native pyperf comparison of plain/callback assemblies; separate CPU/wall operation diagnostics and history-memory measurements |
| [5 - Optimize if required](https://github.com/suvalaki/python-tic-tac-toe/issues/6) | Evidence-backed correction of a measured budget miss, or a recorded decision to retain the baseline | Full behavioural regression checks; differential comparison with scalar reference; same-workload before/after reports; account for dependency, startup, memory, and packaged-size cost |
| [6 - PettingZoo bridge](https://github.com/suvalaki/python-tic-tac-toe/issues/7) | Standard Parallel API around the same environment | API conformance test; direct/wrapped transition equivalence; per-player views and rewards; seeding; session resets; termination and truncation mapping |
| [7 - Predictor and training](https://github.com/suvalaki/python-tic-tac-toe/issues/8) | Collected trajectories, shared model/encoder, supervised trainer, artifact loading, and expected-reward policy | Feature/label alignment; chronological separation; context reset; catalogue metadata validation; output probabilities; distribution-based reward selection; artifact reload; held-out evaluation and gameplay with the trained policy |

Stage 5 is conditional. Review the baseline and any defined workload budgets;
record a no-change decision when no material miss is established. The initial
baseline has no numerical targets and makes no budget-compliance claim.
At stage 7, repeat the stage-4 workload to attribute new inference and collection
costs separately from the engine baseline.

### 10.1 Common completion gate

Each stage passes its focused pytest tests and applicable configured checks before
the next implementation stage. Tests live in dedicated `tests/` directories and
exercise invariants and public behaviour rather than duplicating implementation.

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
