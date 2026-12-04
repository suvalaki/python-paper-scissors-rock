# Rock-paper-scissors policy trajectories

Independent `rps-policy-trajectories` / `rps_policy_trajectories` project.
`RpsPolicyTrajectoriesSettings` requires a provider `plan`, `first` policy settings
and `second` policy settings. Its named builder binds `Gesture` and
`STANDARD_GAME`; generation and validation delegate to `policy-trajectories`.

The typed policy union includes fixed/random and the ten deterministic history
strategies. The factory constructs fresh instances and explicitly registers
feedback when their declared settings require it. There is no duplicated engine
loop, optimizer or history algorithm. Adaptive learner settings are excluded from
this initial reproducibility contract. Defaults do not silently choose opponents,
seeds, counts or mappings. No persistent cache or market dependency is added.
