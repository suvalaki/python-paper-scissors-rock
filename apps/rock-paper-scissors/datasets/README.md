# Maintained rock-paper-scissors dataset definitions

This tree contains reviewed definition scaffolds, mappings and partition recipes,
not generated histories or provider implementations. Reusable implementations
remain under [packages/datasets](../../../packages/datasets/README.md).
Each exposed specialization mirrors its provider directory and will become an
independent registered distribution when implemented. These directories have no
package manifests and are excluded from workspace discovery by the explicit
top-level app membership.

| Specialization | Future distribution / import | Declared binding |
|---|---|---|
| [fixed-actions](fixed-actions/README.md) | rps-fixed-actions / rps_fixed_actions | Gesture and the app catalogue |
| [seeded-random-actions](seeded-random-actions/README.md) | rps-seeded-random-actions / rps_seeded_random_actions | Gesture and an explicit seed plan |
| [policy-trajectories](policy-trajectories/README.md) | rps-policy-trajectories / rps_policy_trajectories | App game plus reconstructible policy factories |
| [stock-close-actions](stock-close-actions/README.md) | rps-stock-close-actions / rps_stock_close_actions | Typed bands, thresholds and exhaustive Gesture mapping |

Each future package owns its named concrete settings, builder and focused tests;
it delegates generation, loading, validation and caching to its corresponding
shared provider. Import the game from `rock_paper_scissors.game`; shared providers
never import this app. No market source, threshold or action assignment is selected.

The [partition recipes](partitions.md) describe cold-start, chronological
train/validation/test boundaries. Generated data belongs in explicitly configured
artifact storage such as `artifacts/datasets/`; raw snapshots and derived caches
belong under a separately configured cache root such as `.cache/datasets/`.
Neither directory is an input-code package. Portable inference tables and resumable
training checkpoints are separate artifacts with different schemas.
