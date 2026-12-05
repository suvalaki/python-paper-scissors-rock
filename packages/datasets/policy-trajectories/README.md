# Policy trajectories

Independent `policy-trajectories` project, import `policy_trajectories`. Core uses
only `game-engine`, `dataset-support` and the standard library. Optional
`[settings]` provides `PolicyTrajectoriesSettings` for explicit segment count,
round limit, seed and construction limit. Applications supply the exact
`MatrixSpecification[ActionT]` and two `TrajectoryPolicyFactory[ActionT]` values.

`PolicyTrajectoriesBuilder[ActionT]` returns a typed reader of
`MaterializedRound[MatrixObservation[ActionT], ActionT]` and concrete
`TrajectoryProvenance[ActionT]`. Each segment owns a fresh standard matrix
environment and independent managed policies. `SessionPlan` alone gathers hidden
choices, commits rounds, appends history, delivers feedback and closes policies.
The provider never adds a second learning/update path.

Factories implement the declared `ManagedPolicy` combined decision, feedback and
close contract. Parameters must remain fixed; recurrent/history memory and owned
RNG may evolve within a segment and reset through fresh construction.
`DecisionOnlyPolicy` and `FeedbackOnlyPolicy` are explicit resource-free adapters.
Resource-owning policies implement the combined contract directly. A factory
owns failed construction; successful returned instances transfer to the provider.
Underlying identities are retained for this bounded build and checked in constant
time, including across resets. Reusing a policy is rejected and never closed twice.

Output is published only after required feedback and cleanup succeed.
`TrajectoryBuildError` carries the runtime report and all confirmed committed
records, including previous segments. `TrajectoryConstructionError` preserves
previous segments and chains the construction/ownership exception (including
cleanup exception chains). Process-control exceptions propagate after cleanup.
No exception path returns a complete artifact or silently retries a round.

Before publication, validation replays the declared matrix/reset recipe. It
rejects missing/reordered/duplicate decisions, cross-session leakage, inconsistent
perspectives/state/actions/rewards/specifications and false boundaries. The
standard matrix environment continues indefinitely: final rounds are collection
cutoffs, not fabricated termination. A forged terminal record is rejected; a
future terminating environment requires a matching declared validator.

Provenance records the specification, fresh session contexts, seed plan, policy
recipes and Python/engine/provider versions. Segment environment seed is
`seed + segment`; player seeds are `seed + 2*segment` and the next integer.
Factory recipes must identify the actual implementation/configuration. RPS
recipes record installed concrete-policy versions and their settings JSON.
Repeated builds reproduce actions under those conditions, but new session UUIDs
mean they do not promise byte-identical records. There is no portable loader,
adaptive snapshot generation or persistent cache; those require later contracts.

Tests cover direct-runtime equivalence, private feedback/reset, construction and
cleanup failures, interruption, corrupted histories, generic type rejection and
framework-free imports. [RPS specialization](../../../apps/rock-paper-scissors/datasets/policy-trajectories/README.md).
