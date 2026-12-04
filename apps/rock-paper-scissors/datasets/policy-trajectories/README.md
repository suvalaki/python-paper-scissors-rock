# Rock-paper-scissors policy trajectories

Scaffold for `rps-policy-trajectories` / `rps_policy_trajectories`.
Future `RpsPolicyTrajectoriesSettings` and `RpsPolicyTrajectoriesBuilder`
supply STANDARD_GAME, Gesture, reconstructible policy factories, independent seeds,
reset/segment limits and the app's chronological partition recipe to the reusable
matrix-game trajectory provider.

The shared provider remains the sole materialization driver of its fresh owned
environment. This specialization adds no transition loop, reward calculation,
learner update, loading or cache implementation. Start with reconstructible
nonadaptive/frozen policies; adaptive snapshots and offline replay are deferred.
Future package tests cover both perspectives, one-step/one-update ownership,
boundary identity and delegation. No provider implementation or manifest exists yet.
