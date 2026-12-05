# Maintained rock-paper-scissors dataset definitions

This tree contains independently packaged game specializations and partition
recipes. Fixed/random settings, builders and tests are implemented in D1;
trajectory settings/builders/tests are implemented in D2; stock transforms and optional Yahoo composition are implemented in D3. Reusable algorithms remain
under [packages/datasets](../../../packages/datasets/README.md), while shared
contracts live in `packages/dataset-support`. Each implemented specialization is
explicitly registered with the workspace. Generated histories live elsewhere.

<div align="center">

| Specialization | Distribution / import | Declared binding |
|---|---|---|
| [fixed-actions](fixed-actions/README.md) | rps-fixed-actions / rps_fixed_actions | Gesture and the app catalogue |
| [seeded-random-actions](seeded-random-actions/README.md) | rps-seeded-random-actions / rps_seeded_random_actions | Gesture and an explicit seed plan |
| [policy-trajectories](policy-trajectories/README.md) | rps-policy-trajectories / rps_policy_trajectories | App game plus reconstructible policy factories |
| [stock-close-actions](stock-close-actions/README.md) | rps-stock-close-actions / rps_stock_close_actions | Typed bands, thresholds and exhaustive Gesture mapping |
| [aapl-market-news](aapl-market-news/README.md) | rps-aapl-market-news / aapl_market_news | Packaged price/news sources and availability conventions |

</div>

Each package owns its named concrete settings, builder and focused tests;
it delegates generation, loading and validation to its corresponding
shared provider. Import the game from `rps_game_definition.game`; shared providers
never import this app. The independently selected Yahoo loader reuses yfinance. Thresholds, basis and mappings remain
explicit configuration, with no implicit action assignment. Persistent caching
belongs to later storage strategies (#52).

The [partition recipes](partitions.md) describe cold-start, chronological
train/validation/test boundaries. Generated data belongs in explicitly configured
artifact storage such as `artifacts/datasets/`; raw snapshots and derived caches
belong under a separately configured cache root such as `.cache/datasets/`.
Neither directory is an input-code package. Portable inference tables and resumable
training checkpoints are separate artifacts with different schemas.

Contextual model recipes live in `rps_policy_support/datasets.toml`. They compose
source providers with reusable named-field transforms; the policy manifest selects
the consumed fields. The dataset does not depend on a policy or an app instance.
