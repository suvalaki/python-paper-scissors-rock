# Policy library

Every reusable policy family has its own project directly under this directory. Each project
owns its implementation, builder, optional settings, package metadata, and tests.
The engine imports none of these projects. The console app selects an opponent
through one concrete settings value and registers its feedback receiver during
assembly.

<div align="center">

| Project | Import | Purpose |
| --- | --- | --- |
| [fixed-policy](fixed-policy/) | `fixed_policy` | Deterministic fixed-action baseline |
| [random-policy](random-policy/) | `random_policy` | Uniform random baseline with an independent seeded generator |

</div>

The ten history-aware projects follow below. Their shared lifecycle, memory, and
response primitives live in [policy-support](../policy-support/) outside this
catalogue. No policy project imports another concrete policy project.

Rule and tabular policy projects use this layout:

```text
<policy-name>-policy/
  pyproject.toml
  src/<policy_name>_policy/
    __init__.py
    policy.py
    builder.py
    settings.py
    py.typed
  tests/
```

## Progression

This progression increases the information used and model complexity. A later
strategy need not win more often against every opponent.

K is the number of declared actions; H is a configured history window. All ten
strategies start with the **first action in catalogue order**. Reward-score ties
also select the first catalogue action. None samples an action or uses a random
generator; session seeds do not affect them.

<div align="center">

| # | Policy / CLI opponent | Decision after a completed round | Additional history memory |
| --- | --- | --- | --- |
| 1 | **Mirror Last** / `mirror-last` | Copy the opponent's last move. | Latest round |
| 2 | **Counter Last** / `counter-last` | Best respond to the opponent's last move. | Latest round |
| 3 | **Win–Stay, Lose–Counter** / `win-stay-lose-counter` | Repeat own move after positive or zero reward; after negative reward, counter the opponent's last move. | Latest round |
| 4 | **Imitate Winner** / `imitate-winner` | Repeat own move after win or draw; after loss, copy the opponent's move. | Latest round |
| 5 | **Cumulative Frequency Response** / `cumulative-frequency` | Best respond to the full empirical distribution of the opponent's session moves. | K counters |
| 6 | **Windowed Frequency Response** / `windowed-frequency` | Use that distribution from only the last H moves; remove expired evidence. | H moves + K counters |
| 7 | **Recency-Weighted Response** / `recency-weighted` | Weight the newest move H, the preceding move H−1, and so on, within the last H moves. | H moves + K counters |
| 8 | **Outcome-Conditioned Response** / `outcome-conditioned` | Count opponent moves following their previous win, draw, or loss; forecast using their latest outcome. Unseen outcomes fall back to cumulative frequencies. | Three K-counter distributions + cumulative counters + predecessor outcome |
| 9 | **Transition Response** / `transition-response` | Count opponent action-to-next-action transitions; forecast from their latest action. An unseen predecessor falls back to cumulative frequencies. | K×K counters + cumulative counters + predecessor action |
| 10 | **Context-Matching Response** / `context-matching` | Find the longest supported suffix of recent joint moves and best respond to its observed opponent successors. Back off to shorter suffixes, then all-window frequencies. | H joint rounds; bounded scratch space |

</div>

Strategies 1–4 are reactive rules. Strategies 5–7 model an unconditional empirical
opponent distribution with increasing control over forgetting. Strategies 8–9
condition that distribution on one part of the prior round. Strategy 10 uses
sequences of joint moves, accounting for both players' behavior.

These counters adapt to observations without learning future-return value
functions or training model parameters. The next progression is finite-history tabular values using skrl:
SARSA and Q-learning are implemented in independent projects. Approximate
[actor-critic](actor-critic-policy/) and [deep-Q](deep-q-policy/) families expose
lightweight configuration and lazy factories here. Each owns its optional
`torch` implementation and uses shared tensor/encoder mechanics from
[neural-policy-support](../neural-policy-support/README.md). Named weights,
dataset references and input bindings live with
[RPS](../../apps/rock-paper-scissors/policies/).

## Finite-history value policies

`sarsa-policy` and `q-learning-policy` are implemented and selectable as `sarsa`
and `q-learning`. The trainer exports portable inference tables and resumable checkpoints. See the
[policy and training architecture](../../docs/policy-architecture.md).

<div align="center">

| Project | Value update / status | Issue |
|---|---|---|
| [sarsa-policy](sarsa-policy/README.md) / `sarsa` | Implemented: skrl tabular SARSA, using the next action actually prepared for play | [#35](https://github.com/suvalaki/python-tic-tac-toe/issues/35) |
| [q-learning-policy](q-learning-policy/README.md) / `q-learning` | Implemented: skrl tabular Q-learning, using the maximum next-state value | [#36](https://github.com/suvalaki/python-tic-tac-toe/issues/36) |

</div>

Each project owns its `policy.py`, `builder.py`, `settings.py`, metadata, typing marker
and tests. Framework-free encoding/contracts extend `policy-support`; optional
skrl adaptation lives separately in `skrl-policy-support`. The training path uses
PettingZoo Parallel and skrl's existing wrapper. Required value updates remain
policy-owned.

The selected objective is continuing discounted reward. A round limit truncates
collection and bootstraps from the actual final observation. A new segment resets
bounded history and prepared actions while retaining learned values; this differs
from the current rule policies' fresh private state.

The first backend-supported implementations are SARSA and Q-learning, with
gamma=0 available as the immediate-reward baseline. Expected SARSA, tabular
Double Q-learning, traces, Dyna-Q and Minimax-Q require a later support/design gate;
neural DDQN is not a substitute for tabular Double Q-learning. Every implementation
step requires dedicated tests, configured quality/coverage/build checks and a fresh
independent validator review before proceeding.

## Behavior and boundaries

Response policies maximize **expected matrix reward over every opponent action**.
For opponent counts or integer weights w, they maximize the sum of
payoff(a, b) × w(b). Normalization divides every score by the same number and
cannot change the maximizer. Countering only the modal action can give a
different answer.

FIRST uses matrix[a][b]. SECOND uses −matrix[b][a], matching the environment even
when a nonzero symmetry tolerance is configured. Exact standard-library
`Fraction` arithmetic preserves ties in the declared finite numeric rewards and
avoids overflow when multiplying large counts or rewards. Inference needs no
NumPy, PyTorch, or training framework. Arithmetic cost grows with numeric bit
length; measure policy throughput before changing this representation.

The shared lifecycle implements the engine's combined `FeedbackPolicy` contract:
`SessionStarted`, ordered `RoundCompleted` feedback, and `SessionFinished`.
Each start resets private history. Choose calls require the current player
observation and never update history, making repeated requests repeatable.
Pending choices and the mutable session history store are never passed in.
Duplicate, skipped, wrong-player, or wrong-session round feedback is rejected
before recording evidence. Use separate instances for concurrent sessions.

Finish is safe even if initialization failed before start. It permits terminal
progress ahead of received feedback, because a required delivery can fail after
the environment commits a round. It clears the active session without inventing
observations for missing deliveries.

For context matching, both the historical context and its successor must be
inside the retained window. Joint moves are ordered as (own, opponent). Contexts
may overlap, but the current suffix has no successor until another round completes.
`minimum_support` counts completed successor rounds. No context table grows over
the lifetime of the match.

The memory column excludes the shared immutable specification and current
observation. Cumulative counters occupy a fixed number of cells; integer bit
lengths can grow with session length. Expected-reward scoring takes K² rational
terms. Context search additionally takes at most O(H × depth²) joint comparisons
with the current direct suffix search.

## Configuration and play

Run commands from the workspace root:

```console
uv run --locked matrix-game play --rounds 10 mirror-last
uv run --locked matrix-game play --rounds 10 counter-last
uv run --locked matrix-game play --rounds 10 win-stay-lose-counter
uv run --locked matrix-game play --rounds 10 imitate-winner
uv run --locked matrix-game play --rounds 10 cumulative-frequency
uv run --locked matrix-game play --rounds 10 windowed-frequency --window 20
uv run --locked matrix-game play --rounds 10 recency-weighted --window 20
uv run --locked matrix-game play --rounds 10 outcome-conditioned
uv run --locked matrix-game play --rounds 10 transition-response
uv run --locked matrix-game play --rounds 10 context-matching --window 100 --depth 3 --minimum-support 2
```

Window sizes are positive integers. Context matching requires window ≥ 2,
1 ≤ depth < window, and minimum support ≥ 1. When support exceeds available
examples, the declared backoff applies.

Each strategy has its own policy class, builder, and settings model:

<div align="center">

| Module suffix | Class prefix |
| --- | --- |
| [mirror_last_policy](mirror-last-policy/) | `MirrorLast` |
| [counter_last_policy](counter-last-policy/) | `CounterLast` |
| [win_stay_lose_counter_policy](win-stay-lose-counter-policy/) | `WinStayLoseCounter` |
| [imitate_winner_policy](imitate-winner-policy/) | `ImitateWinner` |
| [cumulative_frequency_policy](cumulative-frequency-policy/) | `CumulativeFrequency` |
| [windowed_frequency_policy](windowed-frequency-policy/) | `WindowedFrequency` |
| [recency_weighted_policy](recency-weighted-policy/) | `RecencyWeighted` |
| [outcome_conditioned_policy](outcome-conditioned-policy/) | `OutcomeConditioned` |
| [transition_response_policy](transition-response-policy/) | `TransitionResponse` |
| [context_matching_policy](context-matching-policy/) | `ContextMatching` |

</div>

For example, `counter_last_policy.policy.CounterLastPolicy`,
`counter_last_policy.builder.CounterLastPolicyBuilder`, and
`counter_last_policy.settings.CounterLastPolicySettings`.

The ten deterministic projects' inference and builders depend only on `game-engine` and `policy-support`, which
use the standard library. Each policy has its own optional `settings` extra
(for example, `counter-last-policy[settings]`) using Pydantic Settings.
A matrix-specific generic
`HistoryPolicyBuilder[ActionT]` preserves matrix observations and feedback
capability without narrowing the engine's `SupportsActions` builder contract.
Settings are frozen, reject unknown fields, and preserve a literal policy
identity when a play command is serialized. That identity is hidden from CLI help.

Environment prefixes follow the upper-case module suffix, such as
`WINDOWED_FREQUENCY_WINDOW=40`, `RECENCY_WEIGHTED_WINDOW=40`, or
`CONTEXT_MATCHING_MINIMUM_SUPPORT=3`. Explicit constructor or CLI values take
precedence over environment values.

## Research inspiration

Cumulative frequency response follows the empirical-best-response idea associated
with Brown's fictitious play, analyzed in Julia Robinson's
[An Iterative Method of Solving a Game (1951)](https://cs.brown.edu/courses/csci1440/labs/2023/lab01/robinson.pdf).
The windowed and recency-weighted variants are explicit forgetting heuristics in
this library.

Reactive and outcome-conditioned strategies take inspiration from the study of
win/loss/draw-dependent behavior in Wang, Xu, and Zhou's
[Social cycling and conditional responses in the Rock-Paper-Scissors game (2014)](https://arxiv.org/abs/1404.5199).
Our named rules and successor-count models are engineering choices, rather than
reproductions of fitted experimental parameters. Transition and context matching
extend the sequence of empirical predictors. Their position in this catalogue
implies no convergence or superiority claim.

## Validation

Each package has dedicated tests. Cross-policy contracts and shared trajectory
fixtures live under `tests/policy_tests/`. Tests cover genuine completed trajectories,
both player perspectives, arbitrary
catalogue sizes/order, ties and extreme finite payoffs, history eviction, context
support/backoff, lifecycle rejection/reset, dependency isolation, and CLI sessions.
Run the same checks used by CI:

```console
uv run --locked --group learning pre-commit run --all-files
uv build --all-packages
```

Both value policies add explicit adaptive and frozen components. Adaptive construction selects
the optional learning extra; settings and frozen table evaluation remain independent
of Torch/skrl. Unlike the ten rule policies, they retain learned values across
sessions and do not force an opening catalogue action. Both phases use the
same fixed-history encoding and player-relative payoff convention.
