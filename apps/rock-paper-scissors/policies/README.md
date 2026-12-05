# Concrete RPS learned policies

Each folder is an independent project with inference settings, optional training
configuration, entry points and tests together. Generic algorithms remain under
[packages/policies](../../../packages/policies/README.md).

<div align="center">

| Instance | Distribution | Training command | Learning rule |
|---|---|---|---|
| [SARSA](sarsa-policy/README.md) | rps-sarsa-policy | rps-sarsa-train | On-policy table updates and prepared-action handoff |
| [Q-learning](q-learning-policy/README.md) | rps-q-learning-policy | rps-q-learning-train | Off-policy target over a bounded table |
| [PPO](ppo-policy/README.md) | rps-ppo-policy | policy-train train-neural --policy rps-mlp | Frozen actor with a numeric history encoder |
| [DQN](dqn-policy/README.md) | rps-dqn-policy | policy-train train-neural --policy rps-dqn | Frozen action-value network |

</div>

The table learners bind the shared RPS definition and reuse the selected skrl backends. Fixed
history lengths define finite encoded states. Dataset, opponent and self-play
configurations live with the policy; training is never part of the game CLI.
Named resume rejects another policy's checkpoint. Shared game schemas are in
the sibling policy-support project, and generic training machinery remains in
packages/policy-training. Deterministic strategies continue to reuse their generic
packages directly. Neural instances use the separate neural contracts and Torch
backends; their settings load without Torch and their packages own the trained
weights. Both neural opponents are available in the existing CLI/TUI catalogue
when their learning extra is installed.

See [training ownership](../../../docs/policy-architecture.md) and
[dataset consumption](../../../docs/datasets-architecture.md).


The PPO/DQN packages also own generic named model recipes in `instances.toml` and
their `weights/` resources. Dataset IDs and field selections are configuration;
there are no Apple-specific policy implementations. The task catalogue discovers
new recipe IDs without per-model entry points. Use `watch-context` for a model
whose price/news inputs require a dataset context binding.
