# Named AAPL PPO policies

This distribution owns four named configurations and their trained state
dictionaries: `market-mlp`, `market-transformer`, `market-news`, and
`market-two-tower`. Reading its TOML catalogue requires no Torch or dataset.

The `learning` extra selects the reusable actor-critic Torch implementation. The
`training` extra additionally binds the [AAPL dataset](../../../datasets/aapl-market-news)
to the [ticker task](../../README.md) and the existing shared trainer.

```console
uv run --locked --group learning policy-train evaluate-neural --policy market-two-tower
```

See the [training guide](../../../../docs/train-market-rl.md) and
[held-out report](../../../../benchmarks/reports/market-rl/README.md).
