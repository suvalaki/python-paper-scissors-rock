# AAPL policy instances

The [PPO manifest](ppo-policy/src/aapl_ppo_policy/policies.toml) defines four named instances: a numeric MLP, a Fourier time-series Transformer, news fusion, and a two-tower model. The [DQN manifest](dqn-policy/src/aapl_dqn_policy/policies.toml) defines a numeric action-value policy. Each package ships its matching weights.

Replay a policy by passing its instance ID to the shared trainer.

```sh
uv run --locked --group learning policy-train evaluate-neural --policy market-two-tower
```

The [evaluation report](../../../benchmarks/reports/market-rl/README.md) compares their decisions on the same held-out AAPL sessions.
