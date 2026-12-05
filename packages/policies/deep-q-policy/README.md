# DQN policy

Base configuration and factories load without Torch. The optional `deep-q-policy[torch]`
extra selects shared `neural-policy-support[torch]`. This policy owns its action-value network, replay buffer and DQN optimization
under its own `torch` namespace; construction imports those modules on demand.

The app owns input schemas, dataset bindings, named configurations and trained
artifacts. A ticker identifies training provenance, not a policy implementation.
See [the app bindings](../../../apps/rock-paper-scissors/policies/README.md) and
[neural architecture](../../../docs/deep-learning-architecture.md).
