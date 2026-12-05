# Neural policy contracts

This framework-free package defines `Inference[ObservationT, ActionT]`, immutable
`FeatureWindow` observations, architecture identities, and validated PPO/DQN
optimization parameters. It has no dependency on policy-support, Torch, NumPy,
the trainer, datasets, or a game definition.

Domain bindings retain completed history as owned Python values. A selected
backend converts those values at the inference boundary. Tensor encoders,
optimizers, replay buffers, and weights readers live in
[the backend packages](../backends/README.md).
