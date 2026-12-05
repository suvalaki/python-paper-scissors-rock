# Train a neural policy

Use the same trainer to learn a three-way decision from game history or ticker data. Each policy ID selects its task, observation encoder, and learning algorithm.

## Replay a shipped policy

From the repository root, evaluate the two-tower AAPL policy on its held-out dates. The checkpoint and dataset are packaged locally.

```sh
uv run --locked --group learning policy-train evaluate-neural --policy market-two-tower
```

For an interactive RPS match, use the opponent ID from the game catalogue.

```sh
uv run --locked --group learning rock-paper-scissors play ppo-pretrained --rounds 20
```

## Train and evaluate your own weights

Train the same AAPL policy with seed 42, then replay your output. The trainer writes a PyTorch checkpoint and a JSON evaluation report named after the policy.

```sh
uv run --locked --group learning policy-train train-neural --policy market-two-tower --episodes 20 --seed 42 --output artifacts/market-rl
uv run --locked --group learning policy-train evaluate-neural --policy market-two-tower --checkpoint artifacts/market-rl/market-two-tower.pt
```

To run a different experiment, substitute its training ID in both commands and the checkpoint filename. For example, use `market-dqn` to train the deep Q baseline on the same AAPL dates. The RPS game calls the trained opponents `ppo-pretrained` and `dqn-pretrained`.

<div align="center">

| Training ID | Algorithm | What the policy sees |
|---|---|---|
| `rps-mlp` | PPO | Recent moves of both players against a cycling opponent. |
| `rps-dqn` | DQN | The same move history, using a learned value for each action. |
| `market-mlp` | PPO | Numeric price and volume features and the gaps between sessions. |
| `market-dqn` | DQN | The same numeric history, using a learned value for each direction. |
| `market-transformer` | PPO | A Transformer with Fourier features for numeric values and elapsed time. |
| `market-news` | PPO | A learned news embedding joins each session’s numeric features before attention across sessions. |
| `market-two-tower` | PPO | A numeric encoder and a separate text encoder. Rotary position embeddings preserve token order in the text tower. |

</div>

PPO updates the actor and critic from sampled actions and rewards. DQN learns from replayed transitions and periodically copies its action-value network to a target network. To compare the two on identical market dates, run `market-mlp` and `market-dqn`. To measure the effect of the text features, compare the [published news ablations](../benchmarks/reports/market-rl/README.md).

## Read the market results

At a session close, the policy predicts whether the next close will be down, flat or up. A move within ±0.5% is flat. A correct forecast scores +1 and a mistake scores −1. Each pass revisits the same 353 training targets. Validation and test use the following 76 targets each. The score measures directional accuracy.

The dataset contains 506 daily AAPL bars and 102 dated Apple announcements. A release becomes eligible after its publication day has ended in California. Empty news periods stay empty. See the [dataset source and timing notes](../packages/datasets/aapl-market-news/src/aapl_market_news/fixtures/README.md) and the [held-out results for all seven policies](../benchmarks/reports/market-rl/README.md).
