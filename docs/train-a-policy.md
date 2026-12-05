# Train a policy

Pick one of the examples below. From the repository root, run its three commands to train an opponent, test it in fresh matches, then play against it.

## SARSA

SARSA learns from the next move it actually chooses, including when it tries a random move.

```sh
uv run --locked --group learning rps-sarsa-train train --segments 10 --table artifacts/sarsa/table.json --checkpoint artifacts/sarsa/checkpoint.json --report artifacts/sarsa/training.json
uv run --locked --group learning rps-sarsa-train evaluate-frozen --table artifacts/sarsa/table.json --report artifacts/sarsa/evaluation.json
uv run --locked rock-paper-scissors play --policy frozen-sarsa -- --path artifacts/sarsa/table.json
```

## Q-learning

Q-learning updates its estimates using the best next move it knows about. It can still try other moves during training.

```sh
uv run --locked --group learning rps-q-learning-train train --segments 10 --table artifacts/q-learning/table.json --checkpoint artifacts/q-learning/checkpoint.json --report artifacts/q-learning/training.json
uv run --locked --group learning rps-q-learning-train evaluate-frozen --table artifacts/q-learning/table.json --report artifacts/q-learning/evaluation.json
uv run --locked rock-paper-scissors play --policy frozen-q-learning -- --path artifacts/q-learning/table.json
```

Use `table.json` to [save a named opponent](add-an-opponent.md). Keep `checkpoint.json` to [resume training](../packages/policy-support/docs/training-walkthrough.md).
