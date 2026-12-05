# Ticker forecast task

This domain library supplies chronological three-direction forecasting episodes
for the existing policy trainer. It is not an executable application and has no
CLI entry point. Install its `training` extra to use its PettingZoo environment.

`news_experiment(sessions, ticker)` accepts typed `MarketSession` records from any
compatible provider. Its immutable snapshot and digest identify the consumed
data. The task uses eight completed sessions, a fixed ±0.5% flat band, and target
date partitions of 70% training, 15% validation and 15% test. Correct predictions
earn +1, mistakes −1. Numeric-only experiments reuse the identical targets.

Feature windows stop before their target session. Previously observed history
may cross a partition boundary; labels and rewards stay in their selected target
partition. Date-only news is joined by the provider before feature construction.
The optional news ablation clears only text inputs on the same held-out dates.

Providers own source files and availability rules. This task owns observation,
label, and reward semantics. The trainer owns collection and outputs. Named AAPL
policy packages bind this task to the [AAPL dataset](../datasets/aapl-market-news).
