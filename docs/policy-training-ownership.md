# Policy-owned game training

The console application assembles and plays policies. It owns no training module
or training entry point. Generic collection, checkpoints, evaluation, diagnostics
and pyperf integration remain in `packages/policy-training`.

Concrete RPS learned-policy instances and their training configuration live in
independent sibling projects:

```text
apps/rock-paper-scissors/
  src/rock_paper_scissors/           # Console/TUI assembly and game profiles
  game-definition/                  # rps-game-definition, engine + stdlib only
    src/rps_game_definition/game.py
  policy-support/                   # rps-policy-support, shared game schemas
    src/rps_policy_support/
      entrypoints.py                # Lightweight optional-dependency diagnostics
      training/                     # Shared game defaults and compatibility schemas
  policies/
    sarsa-policy/                   # rps-sarsa-policy, its own manifest/tests
      src/rps_sarsa_policy/
        settings.py                 # Concrete Gesture inference settings
        frozen_settings.py
        entrypoints.py              # Optional commands, no eager trainer import
        training/                   # SARSA experiments, commands and benchmark profile
    q-learning-policy/              # rps-q-learning-policy, same shape
      src/rps_q_learning_policy/
        settings.py
        frozen_settings.py
        entrypoints.py
        training/                   # Q-learning experiments, commands and profile
  datasets/                         # Independently packaged game bindings

packages/policies/                  # Reusable game-independent policy algorithms
packages/policy-support/            # Reusable policy contracts/encoding/table data
packages/policy-training/           # Reusable training driver and dataset consumers
packages/dataset-support/           # Shared typed dataset records/readers
packages/datasets/                  # Independent reusable providers/loaders
```

`rps-game-definition` owns Gesture, the catalogue and standard payoff matrix.
`rock_paper_scissors.game` re-exports those identities for existing callers. Policies
and datasets import the definition directly, so neither depends on the CLI app.
The game CLI imports the concrete adaptive/frozen policy settings and injects
them through existing engine contracts. Generic policy implementations remain
shared; no second SARSA, Q-learning, collector or reward implementation is added.

```mermaid
flowchart LR
    CLI[Game CLI application] --> Q[RPS Q-learning policy]
    CLI --> S[RPS SARSA policy]
    CLI --> Definition[Shared RPS game definition]
    Q --> GenericQ[Generic Q-learning package]
    S --> GenericS[Generic SARSA package]
    Q --> Definition
    S --> Definition
    Datasets[RPS dataset packages] --> Definition
    Datasets --> Providers[Generic dataset providers]
    QT[Q policy training namespace] --> Trainer[Reusable policy-training]
    ST[SARSA policy training namespace] --> Trainer
    QT --> Shared[Shared RPS policy schemas]
    ST --> Shared
    Shared --> Definition
    Trainer --> Integration[Existing skrl/environment integration]
```

Each policy's named training command accepts that policy's learner schema.
Opponent, self-play and dataset experiments all have explicit concrete models.
Named resume commands validate the loaded experiment against the same schema
before updates or output writes. A SARSA command cannot resume a Q-learning
checkpoint, or vice versa. The reusable trainer performs the actual work once.

Training is optional: install `rps-sarsa-policy[training]` or
`rps-q-learning-policy[training]` when needed. Base inference/configuration imports
do not load the trainer, environment integrations, Torch/skrl or market packages.
Advertised optional commands explain the required policy extra when absent.
The app's old `[training]` meta-extra remains an installation convenience only;
it owns no training code or commands.

New explicit commands are `rps-sarsa-train`, `rps-q-learning-train` and their
`*-training-benchmark` counterparts. Existing `matrix-train`,
`rock-paper-scissors-train` and `matrix-training-benchmark` are supplied by the
Q-learning package's thin compatibility launchers. They preserve the earlier
mixed-learner RPS interface through shared schemas, including SARSA resume.
Generic `policy-train` remains available for explicit arbitrary matrix games.

Tests cover real commands and checkpoints for both policies, wrong-policy resume
with no writes, exact same-policy continuation, dataset/self-play schemas,
blocked-import boundaries and missing optional dependencies. Build/CI includes
all four new projects. Dataset consumption itself is described in
[dataset training](dataset-training.md).
