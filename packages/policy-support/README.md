# Policy support

Shared implementation primitives for independently packaged matrix-game policies:

- `base.HistoryPolicy[ActionT]`: the combined decision/feedback lifecycle.
- `builders.base.HistoryPolicyBuilder[ActionT]`: matrix-specific typed construction.
- `memory/`: abstract cumulative and windowed memory components.
- `response.best_response`: exact expected-reward selection in catalogue order.
- `sample` and `validation`: completed player-relative data and continuity checks.
- `settings/`: optional generic settings contract and count validation.

This library depends only on the game engine and Python's standard library.
Pydantic Settings is available through the optional `settings` extra and is not
imported by inference or builders. The library imports no concrete policy or app.

Every policy remains its own project under `packages/policies/`. See the
[catalogue](../policies/README.md) for algorithms, configuration, and progression.
