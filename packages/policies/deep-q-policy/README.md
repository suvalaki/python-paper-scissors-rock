# Deep Q policy

A numeric history encoder feeds a network that estimates a value for each discrete action. DQN learns from replayed transitions and a target network. The application binds the number and meaning of the inputs and actions, and selects the trained checkpoint.

Instances: [RPS DQN](../../../apps/rock-paper-scissors/policies/dqn-policy/) and [AAPL DQN](../../../packages/ticker-support/policies/dqn-policy/).

Base imports expose validated optimization settings and lazy factories without
installing Torch. Install `deep-q-policy[torch]` to select `torch-dqn-backend`.
Its network and bounded replay learner depend on shared Torch support and never
import PPO, concrete datasets, game bindings or the trainer.
