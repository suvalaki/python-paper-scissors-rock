# RPS SARSA policy

Independent `rps-sarsa-policy` / `rps_sarsa_policy` project. Concrete adaptive and
frozen settings bind Gesture while reusing the generic SARSA implementation.
The `training/` namespace owns SARSA opponent, self-play and dataset experiments,
typed commands, policy-specific resume validation and its pyperf profile.

Select `[training]` to use `rps-sarsa-train` or `rps-sarsa-training-benchmark`.
Base inference imports do not load the trainer or Torch/skrl. Missing optional
dependencies produce an actionable message. A Q-learning checkpoint is rejected
before updates or output writes. Tests cover actual training, exact resume,
dataset/self-play configuration, console policy assembly and dependency isolation.
See [ownership](../../../../docs/policy-training-ownership.md).
