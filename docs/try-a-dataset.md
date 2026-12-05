# Try a dataset

A dataset supplies the opponent’s moves in order. Use one to compare learners against the same sequence. Each learner still chooses its own moves and earns the usual rock, paper, scissors rewards.

## Play or watch recorded moves

Use the example directly in the existing game commands. The engine scores the
live player's choices against the recorded opponent.

```sh
uv run --locked rock-paper-scissors play --dataset docs/examples/fixed-rock.json --partition test
uv run --locked rock-paper-scissors watch --first fixed-paper --dataset docs/examples/fixed-rock.json --partition test --start 1 --rounds 5 --pace 0 --format json
```

`--start` is a zero-based offset inside the chosen partition. The watch example
has two records left, so it plays two rounds. In the TUI, open Play or Watch,
select **Use a recorded dataset**, and enter the file, partition and offset.

For price histories with optional news and neural policies, use the
[neural training guide](train-market-rl.md). The packaged AAPL dataset feeds
chronological forecasts through the shared trainer.

The [fixed-rock example](examples/fixed-rock.json) contains 12 moves. SARSA trains on the first six, in two matches of three rounds each. The next three moves are reserved for validation when comparing settings. The final three are for testing the chosen policy.

## Train on the first six moves

From the repository root, load the example into a shell variable. In Bash or Zsh, run:

```sh
experiment=$(cat docs/examples/fixed-rock.json)
```

In PowerShell 7.3 or later, run:

```powershell
$experiment = Get-Content -Raw docs/examples/fixed-rock.json
```

Then run the same commands in either shell:

```sh
uv run --locked --group learning rps-sarsa-train train --experiment "$experiment" --segments 2 --table artifacts/dataset/table.json --checkpoint artifacts/dataset/checkpoint.json --report artifacts/dataset/training.json
```

## Test on the final three moves

Frozen evaluation uses the learned table without updating it. Open `artifacts/dataset/test.json` and read `results[0].total_reward`: each win adds one, each loss subtracts one, and a draw scores zero.

```sh
uv run --locked --group learning rps-sarsa-train evaluate-dataset-frozen --experiment "$experiment" --partition TEST --seeds "[101]" --table artifacts/dataset/table.json --report artifacts/dataset/test.json
```

## Play against the trained policy

The game only needs the exported table. You now supply the moves that the dataset supplied during training.

```sh
uv run --locked rock-paper-scissors play --policy frozen-sarsa --rounds 3 -- --path artifacts/dataset/table.json
```

To reuse the table by name in the CLI or TUI, [add it to your opponent list](add-an-opponent.md).
