# Neural backends

These optional distributions contain the framework implementations used by
neural policies. Each root module is empty of framework imports. Import the
capability module only when constructing or executing that capability.

<div align="center">

| Distribution | Owns | Required workspace dependencies |
|---|---|---|
| `torch-policy-backend` | Tensor inputs, encoders, immutable greedy inference, and domain-window conversion | `neural-policy-support` |
| `torch-ppo-backend` | Actor/critic heads, PPO sampling, clipped loss and optimization | `torch-policy-backend` |
| `torch-dqn-backend` | Action-value network, bounded replay, Bellman targets and target synchronization | `torch-policy-backend` |

</div>

All three select the locked CPU Torch distribution. DQN additionally uses NumPy
for its owned exploration/replay generator. Neither algorithm backend imports
the other. Numeric MLP construction does not import text or Transformer encoders.
Backends depend on framework-free neural contracts and configuration, never on
an app, a concrete policy instance, a dataset provider, or the trainer.

`actor-critic-policy[torch]` selects the PPO backend;
`deep-q-policy[torch]` selects the DQN backend. Base policy imports and their
configuration do not install or import either backend. Training and frozen
inference reuse the same model definitions. See
[the architecture](../../docs/deep-learning-architecture.md).
