# Pretrained RPS PPO

Uses the greedy actor of a PPO-trained network to choose a move from its last eight rounds. Training used a cycling opponent. Its weights stay fixed during the match.

Play a match from the repository root.

```sh
uv run --locked --group learning rock-paper-scissors play ppo-pretrained --rounds 20
```

The package includes the trained weights. See the [held-out evaluation](../../../../benchmarks/reports/market-rl/rps-mlp.json). Both seats use the same actor with their own move history.
