# Policy trajectories

Proposed independent distribution `policy-trajectories`, import
`policy_trajectories`. No implementation or package manifest yet.

Owns `PolicyTrajectoriesSettings`, `PolicyTrajectoriesBuilder[ActionT]`, a concrete
matrix-game materializer, provenance and dedicated tests. Settings use Pydantic
Settings for segment count/round limits, master seed, declared initial/reset
recipe and version identity. Application assembly supplies two typed policy
factories, a fresh environment factory, specification and reconstructible policy
configuration/snapshots; opaque live policy instances cannot promise replay.

The mirrored `apps/rock-paper-scissors/datasets/policy-trajectories/`
specialization owns named RPS settings/builder/tests and supplies that application's
game definition, policy factories and defaults. It delegates the actual driver,
history validation and caching to this reusable matrix-game provider. This library
is generic across compatible declared matrix games, with no rock-paper-scissors
imports or universal-environment claim.

Proposed output is a reader of `MaterializedRound[MatrixObservation[ActionT],
ActionT]`, including engine joint transitions and factual collection boundaries.
It is complete game experience, unlike a one-sided action series. The builder
runs both policies forward, gathers actions from the same completed context,
commits once, appends the completed transition and delivers each required
player-relative feedback once. It supplies no learner update formula.

Initial implementation should accept reconstructible nonadaptive/frozen policies.
Adaptive policies need an explicit snapshot/update-owner design before support:
policy-owned updates can change subsequent actions and therefore dataset identity.
The provider never advances an instance owned by the interactive runtime or a
training collector. Cancellation/failure does not publish an apparently complete
cache entry; confirmed partial progress remains diagnostic evidence.

Future files: `src/policy_trajectories/{__init__,settings,builder,materializer}.py`,
`py.typed`, focused lifecycle/provenance/replay tests and a registered
`pyproject.toml`. Reuse engine lifecycle/contracts; do not depend on concrete
policies or `policy-training`. Optional PettingZoo/skrl driving belongs to an
explicit later adapter, with exclusive ownership retained.
