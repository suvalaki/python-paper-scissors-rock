# Pretrained RPS DQN

Estimates the value of each move using a deep Q-network trained against a cycling opponent. It plays the highest-valued move and uses the last eight completed rounds.

Play a match from the repository root.

```sh
uv run --locked --group learning rock-paper-scissors play dqn-pretrained --rounds 20
```

The package includes the trained weights. See the [held-out evaluation](../../../../benchmarks/reports/market-rl/rps-dqn.json). Both seats use the same actor with their own move history.
