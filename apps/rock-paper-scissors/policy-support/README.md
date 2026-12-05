# Shared RPS policy configuration

Independent `rps-policy-support` / `rps_policy_support` project. Core contains
lightweight optional-command diagnostics and depends only on the game definition.
Its optional `[training]` namespace provides shared game/experiment schemas,
standard opponent recipes and mixed-learner compatibility command settings.

Each learned policy owns its concrete inference and optional training configuration
under `../policies/<policy>/`. Generic collection, evaluation, checkpointing and
measurements stay in `packages/policy-training`. Generic lifecycle/encoding/table
mechanics stay in `packages/policy-support`. This package duplicates none of those
algorithms and imports no console application. See
[ownership](../../../docs/policy-architecture.md).

The `settings`/`neural` extras provide framework-free model input settings. The
`dataset-context` extra adds app-owned source recipes and contextual RPS bindings;
it does not install Torch or the trainer. The `neural-training` extra composes
recorded examples, chronological partitions and the generic prediction adapter.
PPO/DQN packages select their own optional numerical implementations.
