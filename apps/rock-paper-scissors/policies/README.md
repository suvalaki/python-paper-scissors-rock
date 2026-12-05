# Concrete RPS learned policies

Each folder is an independent project with inference settings, optional training
configuration, entry points and tests together. Generic algorithms remain under
[packages/policies](../../../packages/policies/README.md).

<div align="center">

| Instance | Distribution | Training command | Learning rule |
|---|---|---|---|
| [SARSA](sarsa-policy/README.md) | rps-sarsa-policy | rps-sarsa-train | On-policy table updates and prepared-action handoff |
| [Q-learning](q-learning-policy/README.md) | rps-q-learning-policy | rps-q-learning-train | Off-policy target over a bounded table |

</div>

Both bind the shared RPS definition and reuse the selected skrl backends. Fixed
history lengths define finite encoded states. Dataset, opponent and self-play
configurations live with the policy; training is never part of the game CLI.
Named resume rejects another policy's checkpoint. Shared game schemas are in
the sibling policy-support project, and generic training machinery remains in
packages/policy-training. Deterministic strategies continue to reuse their generic
packages directly; future neural instances can follow this same folder structure.

See [training ownership](../../../docs/policy-architecture.md) and
[dataset consumption](../../../docs/datasets-architecture.md).
