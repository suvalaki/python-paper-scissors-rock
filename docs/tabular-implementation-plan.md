# skrl tabular learning implementation plan

Status: T0's framework-free foundation and T1's PettingZoo-to-skrl bridge are
implemented and under review. T2 implements the typed skrl learner backends; T3 implements the independent SARSA
policy, followed by T4's independent Q-learning policy. T5 training/artifacts are implemented and under review.
Tracking: [architecture decision #31](https://github.com/suvalaki/python-tic-tac-toe/issues/31)
and [workspace roadmap #11](https://github.com/suvalaki/python-tic-tac-toe/issues/11).
The [architecture](../architecture.md#52-pettingzoo-to-skrl-integration) defines
the component contracts and diagrams.

## Accepted decisions

- Use skrl's PyTorch-backed tabular SARSA and Q-learning agents for value updates.
- Use fixed-length completed joint histories as a finite, declared state domain.
- Optimize continuing discounted reward with 0 <= gamma < 1. A round limit is a
  collection cutoff: bootstrap from its actual final observation, then reset
  segment context. Remaining rounds are not part of the state.
- Keep every concrete policy in its own project under `packages/policies/`,
  matching existing `policy.py`, `builder.py`, `settings.py`, typing marker and tests.
- Keep the engine and existing rule policies independent of learning dependencies.
- Required updates stay in policy-owned backends or collector delivery. Diagnostic
  callbacks observe updates; optional callback failures cannot silently drop them.
- Build one step at a time, with tests and a fresh independent validator review
  before the next step.

The framework path is:

```mermaid
flowchart LR
    Trainer["Tabular training application"] --> Typed["game-skrl bindings"]
    Typed --> Stock["skrl PettingZooWrapper"]
    Stock --> PZ["game-pettingzoo Parallel API"]
    PZ --> Core["Core environment"]
    Trainer --> Learners["Policy-owned skrl learner backends"]
    Learners --> Table["Finite state-action tables"]
```

The driver collects both actions before stepping the environment once. Interactive
play uses the existing match runtime instead of the training driver; both consume
the same policy-owned learner components. The wrapper is not itself an updater
and does not assemble independent single-agent learners automatically.

## Implementation order

| Step | Issue | Deliverable | Focused tests and required review |
|---|---|---|---|
| T0: finite-state contracts | [#33](https://github.com/suvalaki/python-tic-tac-toe/issues/33) | Generic encoder/learner/action contracts, bounded joint-history IDs and minimal factual round-boundary delivery | Exhaustive small encoders and startup lengths, typing fixtures, size preflight, both perspectives, true ending/cutoff/failure regressions; clean contract validator |
| T1: PettingZoo-to-skrl bridge | [#7](https://github.com/suvalaki/python-tic-tac-toe/issues/7) | Implemented: `game-pettingzoo` plus `game-skrl`, reusing the stock Parallel wrapper | PettingZoo conformance, direct/wrapped reward and transition equivalence, stable spaces, correct final observations/flags, reset/seeding, dtype/shape validation and both players; clean integration validator |
| T2: skrl backend lifecycle | [#34](https://github.com/suvalaki/python-tic-tac-toe/issues/34) | Implemented: typed skrl model/agent adapters, prepared-action handoff, owned RNG context and snapshots | Hand-calculated update targets, exploratory SARSA action continuity, per-learner RNG under interleaving, single-update delivery, terminal/cutoff handling, faults and dependency isolation; clean algorithm/lifecycle validator |
| T3: SARSA policy | [#35](https://github.com/suvalaki/python-tic-tac-toe/issues/35) | Implemented: independent `sarsa-policy` project, adaptive/frozen components, policy-owned configuration and CLI assembly | Public builder/settings, retained values versus fresh context, repeated decisions, cancelled/failed sessions, both player positions, arbitrary catalogues and isolated wheel; clean policy validator |
| T4: Q-learning policy | [#36](https://github.com/suvalaki/python-tic-tac-toe/issues/36) | Implemented: independent `q-learning-policy` project using the same validated infrastructure | A numerical case distinguishing Q-learning's maximum target from SARSA's exploratory action, gamma=0 baseline, reset/retention, configuration, CLI, and wheel isolation; clean policy validator |
| T5: training and artifacts | [#37](https://github.com/suvalaki/python-tic-tac-toe/issues/37) | Implemented: packages/policy-training, validated portable tables, safe-boundary checkpointing and evaluation | End-to-end collect/train/export/reload/play, frozen-table immutability, invalid artifacts, seeded resume at segment boundaries, multi-seed evaluation and callback/pyperf evidence; clean end-to-end validator |
| Phase 2B: neural prediction | [#8](https://github.com/suvalaki/python-tic-tac-toe/issues/8) | Later supervised next-move predictor in its own policy and training projects | Chronological label alignment, encoder sharing, artifact compatibility, prediction/reward evaluation and gameplay; fresh validator review |

Dependency chain: **#33 -> #7 -> #34 -> #35 -> #36 -> #37 -> #8**.
The later predictor remains planned Phase 2 work, after the tabular sequence.
The original documentation milestone created no implementation projects or
learning dependencies. T0 adds its foundation inside the existing engine and
policy-support projects. T1 adds the two optional integration projects and a locked
CPU learning development group; future projects are created in their scoped step.

## Boundaries and package ownership

| Location | Planned contents |
|---|---|
| `packages/game-engine` | Minimal engine-neutral committed-round facts needed for accurate ending classification; no learner, encoder table, tensor or optimizer |
| `packages/policy-support/src/policy_support/tabular` | Framework-free generic contracts, bounded encoders, state identities, metadata and artifact validation |
| `packages/skrl-policy-support` | Shared concrete skrl agent/table adapters, action handoff and owned RNG handling; no concrete domain policy or environment driver |
| `packages/integrations/game-pettingzoo` | Standard Parallel environment with player-relative Discrete observations and stable action mappings |
| `packages/integrations/game-skrl` | Stock wrapper assembly, validated tensor boundary and typed bindings against framework-free contracts; no dependency on the concrete learner-support project |
| `packages/policies/sarsa-policy` | Concrete SARSA policy, settings, builder, metadata, dedicated tests and optional learning dependencies |
| `packages/policies/q-learning-policy` | Concrete Q-learning policy with the same project structure |
| `packages/policy-training` | Experiment settings, one-driver collection, opponent schedules, evaluation and artifact lifecycle |

Every new project gets its own `pyproject.toml`, `src/`, `tests/` and typing marker.
Declare generic contracts in dedicated `base.py` modules before specializing them.
Use named implementations and composed strategies for adaptive/frozen behavior,
action selection and update handling. Do not add a behavior-mode boolean or a
single package containing multiple concrete policies.

Learning dependencies remain optional to baseline gameplay. A selected adaptive
policy may load skrl and Torch; a frozen table evaluator can use framework-free
validated data. Future dependency groups/check commands must make full learning
tests explicit without silently skipping them when a backend is missing.

## Correctness gates that precede policy construction

The state domain is finite by construction. For C choices and H completed joint
moves, context count is `sum(C ** (2*h), h=0..H)`; for C=3/H=2 this is 91
contexts and 273 values. Any backend terminal row is additional declared storage.
Validate table cardinality, numeric range, dtype and memory budget before
allocation. A bounded encoder is not a claim that it captures a longer-memory
opponent's complete state.

Stage T0 must publish the final committed boundary before its required learning
delivery. Session-finish counts alone cannot recover an undelivered sample.
Suppress bootstrap on true environment termination and retain it on round-limit
cutoffs. Use the real final observation, never the following reset observation.
True termination dominates if it coincides with the cutoff.
Cancellation before commitment adds no sample. Preserve the engine's committed
progress when another required component fails.

Stage T2 must prove exploratory SARSA next-action identity. Stock skrl samples a
bootstrap action inside the update; blindly calling action selection again can
draw a different action. Preserve and hand off the sampled action through a
typed model/action adapter. This is adapter behavior, not permission to copy or
replace the update formula. Repeated choose calls use the same decision identity
and cached action.

Keep one environment/sample per learner update initially. Explicitly isolate
learner random streams and test that interleaving two learners preserves the
equivalent independent sequences. Updating a learner in both the policy and a
trainer is prohibited. If a backend exception leaves mutation uncertain, stop and
quarantine it; do not automatically replay the transition.

Reset bounded history and prepared actions at a segment boundary while retaining
learned values, update counters and exploration state. Frozen evaluation retains
values unchanged. Do not reuse the existing rule-policy base's forced opening
action or full private-state reset for learned policies without adapting those
semantics.

## Artifact and experiment gates

An inference export records table data, action order, matrix identity/tolerance,
player payoff convention, encoder/history schema, shape/dtype, discount/objective,
learner version and settings. Reject non-finite or incompatible data. Portable
interchange uses validated data rather than unrestricted pickle.

A resumable checkpoint is a different schema, including RNG, update counts,
schedule state, opponent configuration and next segment identity. Exact resume
also needs any persistent adaptive opponent's learned state, counters and RNG.
Initially restrict exact resume to reset/reconstructible opponents or save every
owned persistent participant; reject a claim of exact resume when an opaque
opponent cannot be restored. Initial resume is at a completed segment boundary
only; mid-segment restore needs a later environment/transient-state design.

Train against fixed and matched-memory opponents first. Evaluate separate frozen
components on held-out sessions/seeds, both positions, and noncyclic matrices.
Then compare with the existing policy catalogue; report adaptive opponents and
self-play separately. A uniform random opponent is a negative control. Correctness
tests verify exact behavior; learning reports show multi-seed returns without a
flaky short-run guaranteed-win assertion.

Reuse the current callbacks and pyperf for decision/update/collection costs,
startup and retained memory. There are no numerical performance targets. Record
measurements and attribute regressions before deciding on optimization.

## Completion gate for every step

1. Implement only the linked issue's scoped component, with focused pytest tests.
2. Run Ruff formatting/linting, strict ty, Bandit, Radon/Xenon, branch coverage,
   lockfile validation and affected wheel/sdist builds through uv. Add new sources,
   tests, workspace members and optional dependency scopes as their stage begins.
3. Run Windows and Linux checks for the supported CPU dependency set. Verify
   isolated engine/baseline imports and optional policy installations. Retain and
   inspect both XML/JSON coverage reports; report gaps and checks not run.
4. Spawn a fresh read-only validator with architecture and issue context. Require
   an explicit assessment of correctness, completeness, typing and boundaries.
   Address findings, rerun affected checks and obtain re-review before continuing.
5. Commit and push an issue-linked `codex/` branch, open a stacked PR, and update
   the issue/roadmap with evidence. Keep acceptance incomplete until its evidence
   exists; do not merge automatically.

The existing Radon/Xenon limits remain B per block/module and A on average.
Hadolint applies only to Dockerfiles. No percentage coverage target is invented.

## Support-gated later algorithms

The broader progression retains Expected SARSA, tabular Double Q-learning,
SARSA(lambda), Dyna-Q and Minimax-Q as proposals. skrl's published tabular agents
cover SARSA and Q-learning; neural DDQN is not tabular Double Q-learning.
Before scheduling another policy, verify backend support and update semantics or
review an explicit new implementation decision. Each would still be a separate
policy project. Minimax-Q additionally changes the objective and introduces
mixed-strategy solving; it is not silently added to the current continuing
opponent-response milestone.

The later supervised predictor in #8 has a next-move classification objective.
Large-state approximate value learning is a separate future design, rather than
an automatic reinterpretation of that predictor.

## Existing compatibility evidence

A temporary Windows/Python 3.13.14 environment exercised released skrl 2.1.2,
PettingZoo 1.28.0 and CPU PyTorch 2.15.0. Both tabular agents passed numerical
normal, terminal and cutoff updates, and a small two-agent rollout through the
stock wrapper. That probe did not complete the production integration, exploratory
SARSA handoff, per-learner RNG isolation, Linux verification or artifact gates.
Those temporary probes did not alter workspace dependencies. T0 implements only
the framework-free foundation and boundary delivery; it adds no learning dependency
or concrete policy. Framework integration evidence remains a later-stage gate.

## T1 implementation boundary

T1 provides the two optional integration projects, not a learner. See the
[Parallel contract](../packages/integrations/game-pettingzoo/README.md) and
[typed skrl contract](../packages/integrations/game-skrl/README.md) for reset seeds, tensor
representations, float32 rounding, exclusive ownership and quarantine recovery.
Quality hooks and Windows/Linux CI select `--group learning`; baseline game
distributions remain independent. T2 (#34) now adds the actual learner backends,
including SARSA action handoff, owned exploration streams and value updates.
See [skrl policy support](../packages/skrl-policy-support/README.md). T3 (#35) is
implemented: the independently packaged adaptive and frozen SARSA policy.
T4 (#36), the Q-learning policy, is now implemented. T5 (#37) implements the
separate [policy-training application](../packages/policy-training/README.md), portable
table artifacts, exact boundary resume and evaluation/measurement commands. Final
quality, platform and end-to-end evidence is required before marking its gate complete.
