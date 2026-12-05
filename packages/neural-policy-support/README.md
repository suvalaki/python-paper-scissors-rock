# Neural policy support

This package owns framework-free `Inference`, `InputEncoder`, `FeatureWindow`,
named-field projections, missing-value strategies, tokenization and contextual
policy composition. Its base dependencies are the framework-free dataset and engine contracts.
It imports no concrete provider, application, trainer or numerical framework.

`ContextProjection` selects named numeric/text columns explicitly. Its schema
identity includes selected units and field order; additional unselected fields
remain compatible. Required fields reject missing data; `MaskedNumeric` provides
an explicit fill and indicator channel. Text tokenization is shared by training
and inference and records its algorithm/version and shape.

Install `neural-policy-support[torch]` for tensor inputs, shared neural encoders
and immutable inference under `neural_policy_support.torch`. Those modules import
Torch only when selected. Numeric MLP construction does not load text/Transformer
encoders. PPO/DQN networks, optimizers and replay belong to their policy packages.

`ContextualPolicy` combines an injected context source with a typed predictor. Its
engine-facing interface remains unchanged; the delegate sees `DecisionInput`
containing the game observation and permitted context, without driver targets.
See [the architecture](../../docs/deep-learning-architecture.md).
