# Workspace architecture

A round played at the console and a round collected for training must mean the same thing. Both use the same engine to commit choices and calculate rewards, while each supplies its own participants and driver.

## 0. Problem decomposition and design motivation

To decide which parts of rock-paper-scissors can be reused, start with what a player can know before a round and what the game reveals afterward.

### From a round of rock-paper-scissors to a learning problem

Learning is useful even when the scoring rule is known because the opponent commits to a move you cannot yet see.

Suppose you play paper. You earn +1 against rock, 0 against paper and -1 against scissors. If an opponent tends to repeat rock, that pattern changes the expected reward for choosing paper.

<div align="center">

| Game concept | Learning interpretation |
|---|---|
| Choose rock, paper or scissors | Each player has three discrete actions. Together the players select one of nine joint actions. |
| Reveal both moves and score the round | The joint action selects a payoff in the matrix. The environment awards each player their reward and exposes the completed result for the next decision. |
| Use past rounds to choose the next move | A policy chooses how to represent its observations. For example, a one-round history encoder has ten discrete states in RPS: the opening state and the nine possible previous joint moves, ordered as own move and opponent move. |
| Play for a chosen number of rounds or until someone exits | A match gives us an episode of interaction. For tabular training, a round limit ends the collected segment of this continuing game. The learner can still use the final observation to estimate future reward. |

</div>

The three gestures determine the **action space**. The ten states in the example come from a particular policy's **memory**. A policy that ignores history and one that remembers two rounds can therefore play the same game, receive the same rewards and use different learning representations.

### Why the engine and policies are generic

The same scoring procedure works for any ordered catalogue with a compatible payoff matrix. That makes the rules a natural place to separate the reusable engine from a particular game.

We put the catalogue and payoffs in the RPS game definition and implement the round once in the engine. Another simultaneous, two-player symmetric zero-sum matrix game can supply its own definition and reuse the match runtime, policies and console components.

Policies illustrate why we build up the libraries in stages. A random policy needs only the available choices. A counter-last policy remembers the opponent's last revealed move and looks up a best response in the supplied matrix. In RPS, seeing rock makes it choose paper if it expects rock again. A frequency-based policy uses more observations to estimate what the opponent will play. SARSA and Q-learning go a step further and learn action values for an encoded history. Shared policy support supplies memory and encoding where those strategies need them. The engine still asks each policy the same question: given this observation, which action do you choose?

Datasets let us vary the opponent's behavior independently of the learner. For example, two policies can train in separate runs against the same recorded sequence of opponent moves. Their own choices may differ, so the engine computes each run's rewards from the joint actions actually played. The dataset supplies the sequence, the trainer selects the segment and the RPS front end can later assemble a trained policy for play.

### Why the runtime uses interfaces

We want to be able to move a policy or its storage into another process without changing the order in which the game makes decisions and commits rounds.

The match runtime needs a participant that can return a choice and a history store that can append a committed round and return recent records. The application supplies implementations of those contracts. Today gameplay calls policies in process and can store history in memory. A future policy adapter could send the permitted observation to a worker and return its decision. A storage adapter could persist the same completed records in a separate process.

Those adapters would own transport, serialization and failure handling. The match runtime would still control when choices become public, when a round commits and when feedback is delivered. This keeps deployment a decision we can revisit independently of the game rules. Section 6 describes the proposed external-policy protocol.

## 1. Architectural boundaries

Gameplay must be able to use a trained policy without installing the experiment runner. Conversely, training must be able to run the game without opening its UI. Those requirements determine which packages can depend on each other.

### 1.1 Packages from the engine up

A useful way to locate a change is to ask who owns the result. Changing the payoff for a pair of gestures belongs in the RPS definition. Changing how an opponent responds to that payoff belongs in its policy.

<div align="center">

| Package or family | Responsibility | Workspace dependencies that explain its position |
|---|---|---|
| [game-engine](packages/game-engine) | Defines observations, participants, feedback and history contracts. Its scalar matrix environment validates joint actions and computes transitions, rewards and scores. Its match runtime coordinates participants, history and rendering. | Standard library only. The engine calls injected implementations through its own contracts. |
| [policy-support](packages/policy-support) | Shares private policy memory, feedback lifecycle, response selection, finite-history encoders and portable table schemas. | Consumes engine observations and completed transitions. |
| [dataset-support](packages/dataset-support) | Defines shared dataset records, named numeric/text schemas, causal observations, separate prediction targets and materialized readers. | Implements engine history interfaces so a consumer can read a provider's output through a common contract. |
| [Reusable policies](packages/policies/README.md) | Each distribution owns a decision strategy, builder and settings. Fixed and random implement the engine contract directly. Ten history-aware strategies share policy mechanics. SARSA and Q-learning support adaptive play and frozen inference. | All use the engine where applicable. History-aware and tabular policies use policy-support. Adaptive tabular policies select the optional skrl backend. Neural policies own optional Torch implementations and depend on framework-free neural support. |
| [neural-policy-support](packages/neural-policy-support) | Typed inference/context contracts, named input projection, tokenization, and optional shared neural encoders. | Base uses framework-free dataset contracts. Torch is an optional extra. |
| Optional neural implementations | Shared Torch mechanics live inside neural-policy-support; PPO/DQN own their networks and learners in optional torch namespaces. | Extras select numerical dependencies, and deferred imports select implementation modules. |
| [skrl-policy-support](packages/skrl-policy-support) | Builds skrl agents and tables, manages learner RNG and carries a prepared action across decisions. | Uses game-engine, policy-support, skrl and Torch. The caller owns environment advancement. |
| [Dataset providers](packages/datasets) | Reusable ingestion and transformation providers with typed histories and provenance. | Action providers, daily-market-news and market-direction-examples use framework-free dataset contracts. Concrete source instances live under the app. The Yahoo package depends on stock-close-actions and dataset-support and owns the downloader dependencies. |
| [Environment integrations](packages/integrations) | Expose simultaneous matrix rounds and generic recorded prediction episodes through the PettingZoo Parallel API. | `game-pettingzoo` uses engine, policy and dataset contracts; its prediction extra selects shared neural projection contracts. `game-skrl` uses the PettingZoo adapter and skrl's Torch wrapper. |
| [game-cli](packages/game-cli) | Reusable matrix-console assembly, participants, views, match controls, statistics, policy-library interfaces and optional Textual shell. Everying is about a "generic" game. | Uses game-engine and policy-support. The concrete game supplies actions, presentation and recipes. |
| [game-benchmarks](packages/game-benchmarks) | Generic workloads, telemetry, pyperf execution and reporting. | Uses game-engine, game-cli and policy-support. The RPS application supplies its console and startup profiles. |
| [policy-training](packages/policy-training) | Assembles experiments, drives collection, partitions dataset input, evaluates policies and writes checkpoints and inference tables. | Composes the environment adapters, learner backend, reusable policies and dataset-support. Also consumes game-cli and game-benchmarks. |
| [rps-game-definition](apps/rock-paper-scissors/game-definition) | The actual rock-paper-scissors game! Defines Gesture, the ordered catalogue and the RPS payoff matrix once for play, datasets and training. | Uses game-engine directly. |
| [RPS dataset bindings](apps/rock-paper-scissors/datasets) | rps-fixed-actions, rps-seeded-random-actions, rps-policy-trajectories and rps-stock-close-actions specialize the corresponding providers for Gesture. | Gesture bindings use their provider and rps-game-definition. The app also owns the packaged AAPL source and contextual dataset recipes. The trajectory binding assembles concrete rule policies. |
| [rps-policy-support](apps/rock-paper-scissors/policy-support) and [RPS policy bindings](apps/rock-paper-scissors/policies) | Shared RPS defaults and optional training schemas live in support. rps-sarsa-policy and rps-q-learning-policy own their inference settings and named training commands. | Each binding composes the corresponding reusable algorithm, RPS support and game definition. Training extras bring in policy-training. PPO and DQN bindings select their algorithm's optional Torch implementation and shared neural support. |
| [rock-paper-scissors](apps/rock-paper-scissors) | Runnable CLI/TUI, named policy catalogue, manifest and frozen-table imports, play/watch/context assembly and game-specific benchmark profiles. | Uses game-cli, game-engine, the RPS definition, policy-support, rule policies and both RPS learned-policy bindings. Extras select the UI, measurement or learning stack. |

</div>

### 1.2 Dependency direction

A reusable package stays independent of the game that assembles it when both agree on a contract defined lower in the stack. For example, the engine can call an RPS participant even though the application is the package that imports the engine.

In these diagrams **`A --> B` means package A depends on B**. Edges show selected direct workspace requirements. Dashed edges require an extra. The tables and package manifests give the remaining dependencies. Runtime callbacks and files passed between commands have a different direction and are described below.

**Gameplay assembly**

<div align="center">

```mermaid
flowchart TD
    App["rock-paper-scissors"] --> CLI["game-cli"]
    App --> Bind["RPS learned-policy bindings"]
    App --> Rules["Rule policies"]
    App --> Def["rps-game-definition"]
    Bind --> Tab["Reusable tabular policies"]
    Bind --> Def
    Tab -. learning extra .-> Backend["skrl-policy-support"]
    Tab --> Support["policy-support"]
    Backend --> Support
    CLI --> Support
    Rules --> Engine["game-engine"]
    Support --> Engine
    Def --> Engine
```

</div>

**Training and dataset composition**

<div align="center">

```mermaid
flowchart TD
    Commands["RPS learned-policy bindings"] -. training extra .-> Train["policy-training"]
    Train --> Bridge["game-skrl"]
    Bridge --> Parallel["game-pettingzoo"]
    Parallel --> Engine["game-engine"]
    Train --> Learner["skrl-policy-support"]
    Train --> Data["dataset-support"]
    Bind["RPS dataset bindings"] --> Providers["Reusable dataset providers"]
    Bind --> Def["rps-game-definition"]
    Providers --> Data
    Data --> Engine
    Def --> Engine
```

</div>

### 1.3 Runtime and artifact flow

Following one committed round shows who advances the environment and who consumes its result. Following a saved table shows how training can supply gameplay with a policy across separate runs.

<div align="center">

| Path | What happens at runtime |
|---|---|
| Play or watch | The RPS app resolves named policies and assembles a session plan. The engine requests both choices from the same pre-round state, commits one joint transition, records it, delivers registered feedback and renders the result. A policy can update its private state on that feedback. |
| Dataset-backed training | A provider exposes a typed history. Training validates and snapshots a one-sided action series, or explicitly projects one player from a validated trajectory. The series supplies the opponent's action to the live collector. The environment computes fresh rewards against the learner's actual choices. |
| Train and evaluate | A policy-owned RPS command supplies game and learner settings to the generic trainer. Its collector advances the wrapped environment once per joint step and delivers each committed result once per actor. A separate evaluation run can use frozen values and held-out inputs. |
| Train, then play or resume | The trainer exports a portable inference table for frozen gameplay. A resumable checkpoint also contains experiment progress and learner state. Only the trainer needs the checkpoint to continue an experiment. |

</div>

### 1.4 Engine, policy support and training ownership

Each state change needs one owner. If both the collector and the policy learned from the same feedback independently, one played round could update the value table twice.

The engine owns the fact that a round committed and both players' rewards. Each policy owns what it remembers and how it responds. The dataset provider owns the source records. The trainer owns the partition, cursor and experiment progress. This division lets the same policy play interactively or train against a recorded sequence while using one reward implementation and one update path per actor.

The RPS game definition is a sibling of the runnable app so dataset builders and training commands can use exactly the same action identities and payoff matrix without importing the UI. Frozen inference reads the framework-free table format, so playing a trained opponent requires neither the trainer nor Torch.

## 2. Contracts and structured data

A separately packaged participant, learner or history store must agree with the engine on what it receives and what it may return. Typed contracts make that agreement checkable when assembling a game.

The game contracts belong to the engine's public API. They live in focused `base.py`
modules. Each concrete component has its own implementation module.

### 2.1 Generic relationships

A policy that returns RPS gestures can only be paired with an environment that accepts those gestures. Carrying the action and observation types through assembly lets the type checker catch an incompatible pairing.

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

The engine can see both committed choices, while a player choosing a move may see only the permitted pre-round information. Giving observations, transitions and feedback distinct shapes makes that information boundary explicit.

<div align="center">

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

</div>

Initially, the public state and state portion of the observation reuse the same
immutable representation. A player's identity and public game specification can
be supplied as stable session context. Pending choices and private policy memory
are never included in the other player's observation.

Sharing a representation initially does not require future environments to expose
their complete internal state. The generic environment contract keeps state and
observation types distinct.

### 2.3 Rules and matrix invariants

Every policy and training run relies on the same catalogue ordering to interpret a reward. Validating the matrix once catches a missing payoff or inconsistent player perspective before either can enter a match history.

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

A new match needs fresh observations, but resetting learned values at the same boundary would erase training progress. Each kind of state therefore has its own lifetime.

Session history starts empty and appends committed transitions in decision order. Full in-memory history exposes the complete log. Bounded retained history exposes a tail and its extent, including the total number of records seen. The runtime uses the history factory supplied in the session plan.

<div align="center">

| State | Lifetime |
|---|---|
| Environment state and session history | One match |
| Uncommitted choices | Private to one round |
| Policy context and prepared action | One session or training segment |
| Tabular values, visits and learner RNG | Persist across segments and can be restored from a compatible training checkpoint |
| Portable inference table | Loaded by a frozen policy independently of the producing experiment |

</div>

Policies receive permitted feedback. Their private history windows and the UI's display window can have different capacities from session storage.

## 3. Runtime lifecycle and state machine

Quitting before the second player chooses and failing after a round is scored have different consequences. The runtime tracks the commit boundary so it can report exactly how much of a match happened.

One interaction step resolves a pair of choices. A session can run for a fixed number of rounds or until exit. A fixed budget classifies the last committed round as a cutoff in a continuing game. Until-exit play imposes no such cutoff.

The learning bridge distinguishes termination from truncation. For this continuing
matrix environment, an externally imposed horizon maps to truncation. Future
rule-defined terminal states use termination. Cancellation and execution failure
remain explicit outcomes, with partial training trajectories handled deliberately
by the collector.

### 3.1 Match runtime states

A renderer or feedback receiver can fail after the environment has already scored the round. Distinguishing collection, commitment and delivery lets the runtime preserve that result through cleanup.

<div align="center">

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

</div>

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

### 3.2 Interactive round sequence

Both players must choose from the same public information, even when a human takes several attempts to enter a valid move. The runtime holds the first choice privately until it can commit the pair.

<div align="center">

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

</div>

Sequential calls do not reveal the opponent's pending action. Concurrent execution
is unnecessary for simultaneity of information. Human input retries remain inside
the console participant, and domain validation is repeated at the environment
boundary.

### 3.3 Cancellation sequence

A player can leave while a choice is pending. Cancellation closes the session and releases its resources without awarding a reward for a round that never happened.

<div align="center">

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

</div>

### 3.4 Runtime callbacks and middleware

When a round is slow, we need to distinguish time spent waiting for input, choosing a move, scoring it and delivering feedback. Middleware wraps those operations so their boundaries and outcomes are recorded consistently. Callbacks let logging and timing consume the same events independently. Policy feedback stays on the required delivery path, so an observer failure cannot silently skip a learner update.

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

<div align="center">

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

</div>

## 4. Console application and component assembly

A match should have the same rules, opponent behavior and result whether someone plays in the terminal or watches in the TUI. Both interfaces build the same session plan and supply their own presentation.

The concrete app resolves commands, named policy recipes and portable table imports. Both the plain console and the Textual shell use the same RPS match assembly for human play and policy-versus-policy watch. The app injects the RPS game definition, participants, registered policy feedback, presentation and history strategy into a single engine session plan.

`game-cli` provides generic matrix-console components, policy-library interfaces, play/watch controls and views of committed state. Its optional Textual shell calls an injected application service. The RPS implementation supplies the policy catalogue, configuration schemas and manifest persistence. Rendering and pacing operate around the engine driver. The concrete game definition lives in its own engine-only distribution.

The [application guide](docs/application-separation.md) describes reusable views and console assembly. The [policy-library guide](docs/policy-library.md) covers the named catalogue, artifacts and commands.

## 5. Policies, learning, and framework integration

Comparing opponents requires holding the game and its reward rule fixed. A rule policy, an adaptive learner and a frozen table all use the same decision and feedback contracts. PettingZoo exposes a simultaneous environment step to skrl. During training the collector owns that step, and each actor receives one required delivery. During play the match runtime drives the environment.

The [deep learning architecture](docs/deep-learning-architecture.md) records the neural contracts, optional Torch modules within their owning packages, dataset composition and lazy import rules. PPO/DQN inference uses trained weights without importing the trainer; normal catalogue/settings/help paths import no Torch. The existing policy-train CLI owns neural collection and evaluation. Ticker prices and news are reusable dataset providers with app-owned configurations. Dataset transforms produce named observations and private outcomes; the generic recorded adapter applies injected reward rules. The app binds those observations to policy input schemas and RPS actions.

The [policy and training architecture](docs/policy-architecture.md) explains the adapter choices, continuing discounted objective, SARSA action handoff, owned RNG and artifact boundaries. The [dataset architecture](docs/datasets-architecture.md) explains how recorded opponent moves enter that same collector.

## 6. Communication contracts and decisions

A policy running in a separate executable still needs the same observation, decision and feedback semantics as a local policy. A transport adapter can preserve those semantics while taking responsibility for serialization and process failures.

### 6.1 Boundaries

Passing a choice within one Python process needs only a typed call. Crossing a process boundary adds message framing and the possibility that a reply never arrives. The communication mechanism follows where the components run.

<div align="center">

| Boundary | Initial communication |
|---|---|
| CLI and engine | Direct typed Python calls |
| Runtime and human participant | Direct participant calls plus renderer calls |
| Engine and in-process policies | Direct policy calls and registered feedback delivery |
| Training collector and bridge | Standard environment API calls |
| Engine and external policies | Future remote adapter implementing the same policy contract |

</div>

The remote-policy adapter uses a typed policy client. A message codec validates
and converts declared wire schemas. A framed channel sends and receives complete
frames. Process startup, monitoring, and shutdown are a separate responsibility.

These are narrow generic contracts. They do not collapse into a dictionary-based
`communicate` function. A framework such as gRPC can implement the typed client
while managing its own lower-level framing and transport.

### 6.2 Proposed external-policy default

A local policy executable may be written in another language and may need to retain learned state between rounds. A long-lived subprocess can preserve that state, and JSON-RPC provides request IDs and explicit errors over ordinary pipes.

The proposed protocol is JSON-RPC 2.0 over subprocess input/output pipes, with one compact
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

The choice of transport depends on what operating a local policy worker actually requires, including how easily a developer can inspect a failed exchange and what each endpoint must implement.

Costs below are engineering and operational judgments for local policy binaries,
not measured latency, memory, or packaged-size results.

<div align="center">

| Option | Benefits | Costs and limitations | Reason to choose it |
|---|---|---|---|
| Custom JSON over pipes | Small application-specific API; readable messages | Own correlation, errors, framing, schema evolution, and conformance behaviour | A deliberately tiny closed protocol |
| JSON-RPC over pipes | Established request/result/error conventions; readable; transport independent | Own typed application schemas, framing, deadlines, and process lifecycle; no generated application bindings | Current proposed balance for local executable policies |
| Protobuf over pipes | Schema-defined binary messages and generated language bindings | Schema compiler and runtimes; binary inspection; custom RPC and framing semantics | Generated cross-language contracts are a priority |
| gRPC with Protobuf | Generated service clients, streaming, and RPC infrastructure | Service lifecycle, endpoint setup, dependencies, code generation, and domain mapping | Independently hosted or shared model services |
| Cap'n Proto RPC | Schema-based binary representation and dependent-call pipelining | New tooling and bindings; limited current use for dependent-call pipelining | A measured workload benefits from its specific features |
| Custom messages using MessagePack | Cross-language binary encoding | Still own schemas and RPC semantics; requires suitable binary framing and inspection tools | Encoding or payload size is a measured bottleneck |
| ZeroMQ messaging | Worker routing and messaging patterns | Additional messaging runtime and queue lifecycle; still own application schemas and policy semantics | Many workers or asynchronous distribution become central |

</div>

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

If a worker disappears after receiving feedback, it may already have updated its policy. Explicit worker states let the adapter stop using that process before a retry can apply the same update twice.

<div align="center">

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

</div>

Session start and finish operate within a healthy worker lifetime. The policy
decides how those events affect context or learned parameters. Initially permit
one outstanding request per worker. A failed state-changing request is not
automatically retried; its effects may already have occurred.

### 6.5 External-policy decision sequence

A valid move for an earlier round can still be a stale reply. The proposed exchange associates each response with its request and delivers feedback only after the joint move commits.

<div align="center">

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

</div>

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

An optimization that helps a long training run can add startup cost to a short interactive match. We measure both workloads before changing the engine they share.

### 7.1 Version-zero baseline

Resolving one scalar round takes one matrix lookup. A standard-library implementation gives us a small gameplay dependency footprint and a reference result against which to check faster implementations.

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

An end-to-end timing alone cannot tell us whether a slowdown came from input, scoring, learner feedback or rendering. Separate measurements show which operation is worth changing.

The measurement suite distinguishes the following costs.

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

No numerical acceptance budgets are set, and no performance SLO is claimed. The [current speed baseline](benchmarks/reports/README.md) records native pyperf
distributions for the scalar engine. Compare identical workloads on the same machine. See the [benchmark guide](benchmarks/README.md) for commands,
artifact boundaries, and limitations.

### 7.3 Conditional optimization sequence

A faster isolated lookup only matters if it improves the workload that motivated the change. The optimization gate ties each change to a measured cost and a repeatable comparison.

1. Establish correctness and record the unoptimized baseline.
2. Profile a representative workload and identify a material budget miss.
3. Address avoidable allocation, copying, repeated validation, or excessive I/O.
4. Re-run correctness tests and the same benchmark against the baseline.
5. Introduce a numerical backend only if the remaining hotspot justifies its
   dependency, startup, packaging, and maintenance cost.
6. Keep or reject the change based on measured improvement and preserved semantics.

If no material budget miss is established, record the decision to retain the
baseline without a numerical dependency. Claim budget compliance only against
explicitly defined targets.
Baseline results should be retained so later policies and integrations can be
compared against the same engine workload.

### 7.4 Possible later numerical backend

Training can generate many independent transitions. If measurements show that per-transition Python overhead dominates, batching those transitions could justify a numerical backend.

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

## 8. Layer documentation

Package contracts and command examples change with their implementations. Keeping those details in the owning layer's guide gives maintainers one place to update them and keeps cross-package decisions visible here.

<div align="center">

| Layer | Where to continue |
|---|---|
| Game engine | [Public contracts](packages/game-engine/src/game_engine/contracts), [match runtime](packages/game-engine/src/game_engine/runtime) and sections 2–3 above |
| Policy | [Policy catalogue](packages/policies/README.md), [shared policy mechanics](packages/policy-support/README.md) and [Policy and training architecture](docs/policy-architecture.md) |
| Dataset | [Dataset architecture](docs/datasets-architecture.md) and [game-specific bindings](apps/rock-paper-scissors/datasets/README.md) |
| Training | [Training package](packages/policy-training/README.md), [dataset consumption](docs/datasets-architecture.md) and [end-to-end training walkthrough](packages/policy-support/docs/training-walkthrough.md) |
| Application | [Application assembly](docs/application-separation.md), [named policy library](docs/policy-library.md) and [reusable CLI](packages/game-cli/README.md) |
| Measurement | [Benchmark workloads and evidence](benchmarks/README.md) |

</div>

The [workspace manifest](pyproject.toml) defines project membership. Each member's `pyproject.toml` defines its base requirements, extras and entry points.

## 9. Architectural decision rationale

A decision is easier to revisit when the original constraint and the cost of the chosen approach are both explicit. The last column identifies the evidence that would justify a different choice.

<div align="center">

| Decision | Benefit | Cost or alternative | Revisit when |
|---|---|---|---|
| Core environment independent of learning frameworks | Reusable game semantics and lightweight gameplay | Maintain an explicit bridge | A real consumer cannot be served by the current contract |
| Public contracts inside engine | One stable API and distribution | Policy consumers depend on that distribution | Independent SDK release or deployment needs justify extraction |
| Separate CLI application | Clear terminal and assembly ownership | Additional workspace project | Distribution requirements materially change |
| Proposed IPC adapter inside engine | External policies are an engine capability | Keep transport modules isolated and optional | A separately reusable transport library earns independent packaging |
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

</div>

These are design choices under the current workload, not claims that one RPC stack
or numerical library is universally fastest. Keep alternatives and the evidence
for changing a decision with the associated implementation milestone.

## 10. Implemented scope and extensions

A proposed component should become a dependency only when a workload needs it. The scalar game, tabular SARSA and Q-learning, dataset-backed training and playback, policy library, play/watch interfaces, and optional neural PPO/DQN progression are implemented. Seven packaged trained policies cover RPS, ticker prices, news fusion and a two-tower encoder; held-out results and baselines are linked from the neural training guide. The [workspace checks](README.md#tests-and-quality-checks) cover testing, package builds and release smoke checks.

The supervised next-move predictor, additional tabular algorithms and external policy worker remain proposals. Persistent dataset storage, historical offline optimization and mid-segment resume also require separate designs.
