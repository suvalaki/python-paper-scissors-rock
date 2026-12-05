# Trained policies on RPS and AAPL

Seven PyTorch checkpoints cover two tasks. On RPS, the numeric DQN won 63 of 64 rounds against a cycling opponent. On AAPL, the strongest learned policies tied at 21 of 76 next-session directions correct. Repeating the previous direction scored 29 of 76.

To replay a packaged checkpoint on the original test data, pass its ID to the shared trainer. For example:

```sh
uv run --locked --group learning policy-train evaluate-neural --policy market-news
```

## Frozen policy results

<div align="center">

| Checkpoint | Method | Validation correct | Test correct | Test accuracy | Mean test reward | Report |
|---|---|---:|---:|---:|---:|---|
| [rps-mlp](../../../apps/rock-paper-scissors/policies/ppo-policy/src/rps_ppo_policy/weights.pt) | PPO | 42/64 | 42/64 | 65.6% | +0.656 | [JSON](rps-mlp.json) |
| [rps-dqn](../../../apps/rock-paper-scissors/policies/dqn-policy/src/rps_dqn_policy/weights.pt) | DQN | 63/64 | 63/64 | 98.4% | +0.984 | [JSON](rps-dqn.json) |
| [market-mlp](../../../apps/rock-paper-scissors/policies/ppo-policy/src/rps_ppo_policy/weights/market-mlp.pt) | PPO | 23/76 | 21/76 | 27.6% | -0.447 | [JSON](market-mlp.json) |
| [market-dqn](../../../apps/rock-paper-scissors/policies/dqn-policy/src/rps_dqn_policy/weights/market-dqn.pt) | DQN | 29/76 | 21/76 | 27.6% | -0.447 | [JSON](market-dqn.json) |
| [market-transformer](../../../apps/rock-paper-scissors/policies/ppo-policy/src/rps_ppo_policy/weights/market-transformer.pt) | PPO | 25/76 | 16/76 | 21.1% | -0.579 | [JSON](market-transformer.json) |
| [market-news](../../../apps/rock-paper-scissors/policies/ppo-policy/src/rps_ppo_policy/weights/market-news.pt) | PPO | 27/76 | 18/76 | 23.7% | -0.526 | [JSON](market-news.json) |
| [market-two-tower](../../../apps/rock-paper-scissors/policies/ppo-policy/src/rps_ppo_policy/weights/market-two-tower.pt) | PPO | 29/76 | 21/76 | 27.6% | -0.447 | [JSON](market-two-tower.json) |

</div>

**RPS.** Both policies trained for 1,280 decisions over 20 episodes. The opponent cycles through the three moves with a seeded initial phase. The test uses a fresh seed for the same opponent. The training-majority action won 21 of 64 rounds.

**AAPL.** Each policy saw the same 353 training targets over 20 passes (7,060 training decisions). Validation used the next 76 targets, July 13 through October 27, 2016. The final 76 targets run from October 28, 2016 through February 16, 2017. Each policy used seed 42, an eight-session window and a fixed training budget. The test set had 13 down, 37 flat and 26 up days. Always predicting down, the training-majority class, scored 13/76. Always predicting flat scored 37/76.

**Effect of news.** The sample includes 102 dated Apple announcements across 506 sessions. Each record contains an original summary of an issuer announcement. Of the 76 test decisions, 12 had newly available news in the latest interval and 52 had news somewhere in the eight-session history. Clearing all news tokens at evaluation changed 15 fusion decisions and 29 two-tower decisions. Accuracy moved from 18 to 17 correct for fusion and stayed at 21 for the two-tower policy. These runs show that the models use text. They do not establish that news improves forecasting.

The results describe one ticker, one historical holdout and one training seed. The reward scores forecasts rather than trades. The [training guide](../../../docs/train-market-rl.md) gives commands to reproduce or replay a policy. The [dataset notes](../../../apps/rock-paper-scissors/datasets/aapl-market-news/src/aapl_market_news/fixtures/README.md) describe sources, timing and coverage.
