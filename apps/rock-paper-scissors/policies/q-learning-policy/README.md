# RPS Q-learning policy

Independent `rps-q-learning-policy` / `rps_q_learning_policy` project. Concrete
adaptive/frozen settings bind Gesture while reusing generic Q-learning.
The `training/` namespace owns Q-learning opponent, self-play and dataset
experiments, typed commands, policy-specific resume validation and pyperf profile.

Select `[training]` for `rps-q-learning-train` or
`rps-q-learning-training-benchmark`. Base inference imports no trainer/Torch/skrl.
Named Q-learning resume rejects SARSA checkpoints before updates or output writes.
Tests cover actual commands, dataset/self-play schemas, exact resume and isolation.

This package also supplies `matrix-train`, `rock-paper-scissors-train` and
`matrix-training-benchmark` through thin compatibility launchers. Those retain
the earlier mixed-learner interface via shared RPS schemas; the game CLI owns
no training entry point. See [ownership](../../../../docs/policy-training-ownership.md).
