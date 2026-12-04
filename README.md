# Game engine workspace

A uv-managed workspace for a typed decision engine and independently packaged
policies, applications, and integrations.

The current library contains generic public contracts, immutable domain records,
scalar matrix rules/environment, match orchestration, and in-memory history.
Independent random, fixed, and ten history-aware policy libraries supply strategies
through the engine's AI participant adapter. A separate console application assembles
these components. Implementation stages are tracked in the
[implementation roadmap](https://github.com/suvalaki/python-tic-tac-toe/issues/11).
[Step 0](https://github.com/suvalaki/python-tic-tac-toe/issues/1) contains the public
API foundation. The [architecture](architecture.md) describes the component
boundaries, staged implementation, and design trade-offs.

## Layout

```text
packages/game-engine/
  pyproject.toml
  src/game_engine/
    contracts/       # Generic component interfaces
    domain/          # Immutable identities, decisions, transitions, and outcomes
    rules/base.py    # Reward strategy interface
    py.typed
  tests/             # Domain, dependency-isolation, and typing checks
  examples/
    type_contracts/  # Positive and intentionally invalid static fixtures
packages/policies/
  random-policy/         # Independent random strategy
  fixed-policy/          # Independent fixed strategy
  mirror-last-policy/    # Each additional policy has the same project layout
  counter-last-policy/
  win-stay-lose-counter-policy/
  imitate-winner-policy/
  cumulative-frequency-policy/
  windowed-frequency-policy/
  recency-weighted-policy/
  outcome-conditioned-policy/
  transition-response-policy/
  context-matching-policy/
  README.md              # Policy catalogue, progression, and usage
packages/policy-support/  # Shared lifecycle, memory, encoding and portable table data
packages/policy-training/ # Separate experiment, checkpoint and evaluation application
packages/game-cli/       # Reusable typed console components and views
packages/game-benchmarks/ # Reusable matrix benchmark machinery
apps/rock-paper-scissors/ # Concrete game, console/TUI, profiles and dataset definitions
benchmarks/              # Workload documentation and versioned evidence
```

Each policy project under `packages/policies/` has its own package metadata,
source, and tests. The [policy catalogue](packages/policies/README.md) explains
the progression, configuration, and usage of every strategy.

The repository root supplies workspace development tools and shared configuration.
The engine has no runtime dependencies outside the standard library. Random and
fixed inference and builders depend only on the engine. History-aware policy
projects additionally share the standard-library-only `policy-support` library.
Their optional `settings` extras provide Pydantic Settings configuration; the CLI requests those
extras explicitly. Python 3.13 is selected by
`.python-version`; the library requires Python 3.13 or newer.

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git, then
run these commands from the repository root:

```console
uv sync --locked
uv run --locked pre-commit install
```

Keep uv available on PATH for commit hooks. Dependencies and workspace members
share `uv.lock`; use uv to manage dependencies and the project environment.

## Public API

Import interfaces from focused modules under `game_engine.contracts`. Domain
records live under `game_engine.domain`, and the reward strategy interface is
`game_engine.rules.base.Rules`.

The contracts preserve observation, action, feedback, and record types across
component boundaries. Feedback is a separate capability from selecting an action.
Session completion, cancellation, and failure have distinct result types. Full
transition records remain separate from player-specific feedback.

`MatrixSpecification` validates square finite zero-sum rewards once; its explicit
absolute tolerance defaults to exact comparisons. `ZeroSumMatrixRules` indexes
catalogue actions once, and `MatrixEnvironment` owns canonical scores and replaces
state only after a complete valid joint action. `MatchRuntime` accepts participants,
a fresh-history factory, a renderer, and explicitly registered feedback receivers.
It retains committed progress when recording or delivery fails. Finalization
diagnostics are returned separately in `RunReport` and never replay a round.

The [console application](https://github.com/suvalaki/python-tic-tac-toe/issues/4)
has its own `matrix-game` entry point and a `python -m rock_paper_scissors` equivalent.

`RandomPolicy[ActionT]` accepts an injected `random.Random` instance; give each
participant its own generator. `FixedPolicy[ActionT]` accepts a selected action
and its ordered catalogue and rejects incompatible observations. Both consume
`SupportsActions[ActionT]` and work with any compatible observation representation.
`AiParticipant[ObservationT, ActionT]` wraps either policy while preserving the
observation/action relationship; lifecycle feedback is registered separately.

Policy packages also own `RandomPolicyBuilder`, `FixedPolicyBuilder`, and their
generic `RandomPolicySettings[ActionT]` / `FixedPolicySettings[ActionT]` models.
The models delegate to those builders and conform to the engine's
`PolicyBuilder[ActionT]` contract. They contain no imports from the console app.
`PlayCommand.opponent` carries exactly one supported policy-settings instance.
The terminal parsing adapter selects that instance and preserves its action type.

## Play

The [application guide](docs/application-separation.md) covers reusable views, the optional
TUI, policy-owned optional training, benchmark suites and Python import migrations.
`matrix-game` remains an alias of the concrete application. Install the `tui`,
`benchmarks` or `training` app extra for the corresponding optional commands.


```console
uv run --locked rock-paper-scissors play --rounds 5 --seed 42 random
uv run --locked rock-paper-scissors-tui play --rounds 5 --seed 42 random
uv run --locked matrix-game play --rounds 3 fixed --choice rock
uv run --locked matrix-game play --help
```

Enter a listed name or number; invalid input is retried. `q` quits and EOF ends
gracefully, preserving completed rounds. Ctrl+C exits with status 130. Completed
and gracefully cancelled sessions exit 0; configuration errors exit 2; runtime or
terminal failures exit 1. The displayed score is the cumulative matrix reward.

Pydantic Settings powers the policy-owned configuration models and the CLI's
composition and parsing layer. Its validation, subcommands, and environment
precedence provide the command interface without a separate parser. For example,
`MATRIX_GAME_PLAY__ROUNDS=5` supplies the round budget; an explicit `--rounds`
overrides it. `RANDOM_POLICY_SEED` configures the policy default; an explicit
`random --seed 7` takes precedence. A policy seed, including zero, overrides the
session seed supplied before the opponent subcommand. Configuration dependencies
are loaded only when their optional settings modules are imported.

## Measure

```console
uv run --locked matrix-benchmark --rounds 10000 --choices 3 --output benchmarks/reports/baseline.pyperf.json
uv run --locked python -m pyperf show benchmarks/reports/baseline.pyperf.json
uv run --locked python -m pyperf compare_to benchmarks/reports/baseline.pyperf.json benchmarks/reports/candidate.pyperf.json --table
uv run --locked matrix-diagnose --rounds 10000 --output benchmarks/reports/diagnostics.json --profile benchmarks/reports/headless.prof
uv run --locked matrix-profile-play --rounds 3 --output benchmarks/reports/interactive.json
```

The [benchmark guide](benchmarks/README.md) describes reproducible workloads,
native pyperf results and comparisons, and separate profiling and memory
diagnostics. pyperf owns worker processes, calibration, warmups, timing statistics,
and benchmark JSON. `--output` requires a new path; a failed run may leave partial
native results, so only a successful command establishes a complete suite.
`--repeats` has been removed; `--processes` controls pyperf worker runs and has
different semantics. Leave calibration controls unset for performance evidence.

The optional benchmark application uses the same session assembly and typed
lifecycle callbacks. Its pyperf dependency stays within `game-benchmarks` and adds
no dependency to the game application, policies, or engine. `matrix-diagnose`
records callback operation statistics and retained Python allocations, with an
optional standard cProfile binary. `matrix-profile-play` retains interactive
callback diagnostics, including human waiting. Diagnostic JSON is separate from
native benchmark JSON and cannot be compared with pyperf. Samples stay bounded
per operation; correctness tests do not assert speed.

The engine separates callback delivery (`callbacks`) from operation execution
(`middleware`), with shared execution models under `contracts.middleware`.
`CallbackMiddleware` connects operation execution to lifecycle logging and
instrumentation. The console application extends the event stages
for configuration, assembly, and terminal operations. Optional observer errors
are bounded diagnostics; required game-operation failures retain committed
progress. Cleanup still runs under process-control exceptions. Benchmarks reject
faulted or incomplete telemetry. See the [callback design](architecture.md#34-runtime-callbacks-and-middleware).

Phase 1 implementation is complete in the stacked review branches. The
[optimization decision](benchmarks/optimization.md) retains the scalar baseline
using historical measurements for their recorded source fingerprint. The
[pyperf migration](https://github.com/suvalaki/python-tic-tac-toe/issues/23)
follows the [callback work](https://github.com/suvalaki/python-tic-tac-toe/issues/21)
in the review stack; retain the old reports as historical evidence and collect a
new native baseline for current comparisons.

## Learning integration and next steps

Phase 2A will use **skrl's PyTorch-backed tabular SARSA and Q-learning**. The
integration path is our core environment -> PettingZoo Parallel -> skrl's stock
PettingZoo wrapper, with typed per-player bindings. Each concrete learner policy
gets its own project under `packages/policies/`; common optional backend adaptation
stays outside those projects and outside the engine.

The task is continuing discounted reward over a fixed-length completed history.
Round limits are collection cutoffs, retaining the actual final observation for
bootstrapping. Learned tables persist across training segments; bounded history
and prepared actions reset. The later supervised neural predictor remains planned
Phase 2B.

The [tabular implementation plan](docs/tabular-implementation-plan.md) links every
stage to its issue, tests, quality/coverage/build checks and a fresh independent
validator review. T0's framework-free contracts and history encoder are implemented
in [policy support](packages/policy-support/README.md#finite-history-foundation).
The [PettingZoo adapter](packages/integrations/game-pettingzoo/README.md) and
[typed skrl bridge](packages/integrations/game-skrl/README.md) now implement T1. Learner
backends are now implemented in [skrl policy support](packages/skrl-policy-support/README.md).
[SARSA](packages/policies/sarsa-policy/README.md) now has its own policy, settings,
builder, frozen evaluator and CLI opponent. [Q-learning](packages/policies/q-learning-policy/README.md)
now provides the matching independent package and CLI command. T5 now adds [policy-training](packages/policy-training/README.md), portable
JSON tables, exact boundary checkpoints, held-out evaluation and measurement commands.

## Tests and quality checks

Run the complete configured quality gate:

```console
uv run --locked --group learning --group datasets --group market-data pre-commit run --all-files
uv lock --check
uv build --all-packages
```

The optional `learning` development group installs the locked CPU integration
stack. Full hooks and CI select learning, datasets and market-data groups; integration tests are not skipped.
Baseline game distributions remain independent of these dependencies.

The Python hooks scan the configured package source and tests, including source
files not yet tracked by Git. The equivalent individual checks are:

```console
uv run --locked --group learning --group datasets --group market-data ruff format --check .
uv run --locked --group learning --group datasets --group market-data ruff check .
uv run --locked --group learning --group datasets --group market-data ty check
uv run --locked --group learning --group datasets --group market-data pytest
uv run --locked --group learning --group datasets --group market-data pre-commit run bandit --all-files
uv run --locked --group learning --group datasets --group market-data pre-commit run radon --all-files
uv run --locked --group learning --group datasets --group market-data pre-commit run complexity --all-files
```

Ruff enforces annotations alongside formatting and lint rules. The type checker
enables all rules at error severity. Radon reports complexity; Xenon enforces at
most grade B per block/module and grade A on average. Bandit scans production
source. Tests include domain invariants, player-view boundaries, isolated
standard-library-only imports, and positive/negative static typing fixtures.

[pytest-cov](https://pytest-cov.readthedocs.io/en/latest/) is a development
dependency that collects branch coverage during the same pytest invocation used
by local checks, commit hooks, and CI. Coverage includes all workspace application
and library source;
the configuration sets no percentage threshold. Every test run prints missing
lines and branches and writes ignored `coverage.xml` and `coverage.json` reports.
The verbose pytest hook keeps the report visible in the quality-check output.
CI retains separate Windows and Linux reports as workflow artifacts for 30 days.
The JSON report includes covered and missing branch counts per file.

The dependency-isolation subprocess deliberately runs with `-I -S`, without
coverage instrumentation. Static typing fixtures also run in subprocesses.
Declarations imported only in those checks can appear uncovered in the main
process report; retain that distinction when interpreting the total.

The invalid fixtures are excluded from the normal type-check scope. Pytest invokes
the locked type checker on each fixture and verifies the intended diagnostic
categories, so missing imports or unrelated failures cannot count as success.
To inspect the examples directly:

```console
uv run --locked --group learning ty check packages/game-engine/examples/type_contracts/valid.py
uv run --locked --group learning ty check packages/game-engine/examples/type_contracts/wrong_policy.py
```

The second command intentionally exits unsuccessfully. The Hadolint hook is
limited to Dockerfiles and skips when none are present. If Dockerfiles are added,
install Hadolint on PATH locally and in CI.

## Build

```console
uv build --all-packages
```

Builds write a wheel and source distribution to ignored `dist/`. The engine wheel
includes its `py.typed` marker. GitHub Actions runs checks and workspace builds on
Windows and Linux.

Dataset providers now live in independent projects under packages/datasets, with
shared mechanics in packages/dataset-support. RPS learned-policy instances and
their optional training live under apps/rock-paper-scissors/policies. The game
CLI owns play only. See [policy ownership](docs/policy-training-ownership.md) and
[dataset training](docs/dataset-training.md) for structure and public contracts.
