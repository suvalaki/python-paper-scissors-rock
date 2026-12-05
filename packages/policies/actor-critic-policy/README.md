# Discrete actor–critic policy

The actor scores available actions and the critic estimates state value. A configuration selects an encoder for numeric history, price and news fusion, or separate numeric and text towers. PPO updates the network from sampled actions and rewards. An application supplies the observations, action catalogue and checkpoint.

Instances: [RPS PPO](../../../apps/rock-paper-scissors/policies/ppo-policy/) and [AAPL PPO](../../../packages/ticker-support/policies/ppo-policy/).

Base imports expose architecture identities, validated optimization settings and
lazy factories without installing Torch. Install `actor-critic-policy[torch]` to
construct or train a model. The numerical implementation lives in
`torch-ppo-backend`; shared encoders and inference live in `torch-policy-backend`.
The builder imports only the selected encoder. Neither backend imports a dataset,
concrete policy instance or the trainer.
