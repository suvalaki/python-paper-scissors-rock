# Matrix-game Parallel adapter

`MatrixParallel[ActionT]` wraps one core matrix environment and an immutable game
specification, preflighted `HistorySpace`, and positive round limit. It implements
the standard [PettingZoo Parallel API](https://pettingzoo.farama.org/api/parallel/).
It does not select actions, update values or start a match runtime.

Player names are fixed `first` / `second`. Action indices follow catalogue order,
independently of domain action identities. Stable Discrete observations encode
completed `(own, opponent)` histories, including startup prefixes and H=0. All
public observation/state indices fit signed int64; the skrl adapter imposes its
stricter int32 boundary. `state_space` is a two-component MultiDiscrete space and
`state()` returns a fresh int64 array containing both completed history IDs.

`reset(seed, options)` restores empty contexts and starts a fresh core session.
Explicit seeds reproducibly initialize distinct action/observation spaces without
changing global RNG state. Options are currently unused and ignored. Seeded
reproducibility covers sampled spaces and game observations, not random session
UUID identity. Observations omit scores, UUIDs and round counters as table keys.

`step` requires exactly both players' integer indices. Both are validated before
any state changes; booleans and fractional actions are rejected. Each call commits
one joint core interaction. A true ending sets termination; a continuing round
limit sets truncation, preserving both actual final observations. Then `agents`
becomes empty. An empty step after completion returns five empty dictionaries;
nonempty steps require reset. No autoreset or terminal-row substitution occurs.

New, faulted and closed environments reject stepping. Unknown progress after a
core/reset failure requires a successful explicit reset. Snapshot checks reject
outside core mutation. `close()` is idempotent and permanent; rendering is a no-op
because this is a headless collection surface. Terminal presentation remains in
the existing application.

Give each core instance one driver. A typed collection can claim the adapter
once; after handing it to [game-skrl](../game-skrl/README.md), interact through
that collection only. This package imports no Torch, skrl, CLI or concrete policy.
It depends on the engine, framework-free policy support, PettingZoo, Gymnasium and
NumPy. Neither integration is a dependency of baseline gameplay.


## Recorded prediction adapter

The optional `prediction` extra adds generic recorded episodes. A
`RecordedPredictionEnv[InputT, TargetT]` receives immutable examples, an injected
array projection and an `OutcomeRule[TargetT]`. It reveals targets only after
actions. `AccuracyRule` scores categorical forecasts; `MatrixOutcomeRule` reuses
engine matrix rules. Input dimensions derive from the selected projection.
Neither adapter imports a concrete source, app, model or learner.
