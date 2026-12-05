# Named AAPL DQN policy

`market-dqn` owns the numeric architecture configuration and trained weights for
the AAPL direction task. Reading its TOML configuration requires no Torch or data.
The `learning` extra selects `deep-q-policy[torch]`; the `training` extra binds
the same AAPL data and target dates used by PPO through the existing trainer.

```console
uv run --locked --group learning policy-train evaluate-neural --policy market-dqn
```

See the [training guide](../../../../docs/train-market-rl.md) and
[held-out report](../../../../benchmarks/reports/market-rl/README.md).
