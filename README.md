# Rock Paper Scissors

Play rock, paper, scissors in your terminal, or take a seat in the audience and watch two policies play each other. Opponents range from “always rock” to SARSA and Q-learning agents that learn as they play.

<p align="center">
  <a href="docs/images/watch.svg"><img src="docs/images/watch.svg" width="300" height="400" alt="Watch after 12 rounds, showing the score, move history and playback controls."></a>
  <a href="docs/images/policies.svg"><img src="docs/images/policies.svg" width="300" height="400" alt="Policy list with Counter last move selected and its strategy explained below the table."></a>
</p>

## Quick start

There are two ways to play: type moves in the **CLI** or use the **TUI** to play and watch matches in a terminal window. Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then set up the game:

```sh
git clone https://github.com/suvalaki/python-tic-tac-toe.git
cd python-tic-tac-toe
uv sync --locked
```

**CLI.** Run `uv run --locked rock-paper-scissors quick-play` to start against a randomly chosen opponent. Enter `rock`, `paper`, or `scissors`. Enter `q` to quit.

For more control, use `play` to choose your opponent and the number of rounds:

```sh
uv run --locked rock-paper-scissors play counter-last --rounds 5
```

**TUI.** Open the menu, then choose **Play** to pick an opponent or **Watch** to see two policies compete:

```sh
uv run --locked rock-paper-scissors-tui
```

[Choose an opponent](docs/opponents.md) · [CLI options](docs/cli.md) · [Watch controls](docs/policy-library.md#playing-and-watching)

## What you can do

| Feature | Try it |
|---|---|
| Choose from 16 built-in opponents and inspect their settings. | [Opponent catalogue and defaults](docs/opponents.md) |
| Play a fixed number of rounds or keep going until you exit. Follow the score, move history, win rates and streaks as the match unfolds. | [Match statistics](docs/policy-library.md#statistics-and-recent-history) |
| Create a named opponent, import a shared TOML recipe, or register a trained table for frozen play. | [Add an opponent](docs/add-an-opponent.md) |
| Train a tabular learner, evaluate it on held-out matches, and play against the exported policy. | [Train SARSA](docs/train-a-policy.md#sarsa) · [Train Q-learning](docs/train-a-policy.md#q-learning) |
| Train against a repeatable sequence of moves, test on later moves, then play against the trained opponent. | [Try a dataset](docs/try-a-dataset.md) |
| Measure headless and console performance, compare runs, and inspect saved reports. | [Benchmark commands](benchmarks/README.md) |

## Run a three-policy round robin

These three CLI matches pair every opponent once. Each prints its own result. A pace of zero runs the rounds without a spectator delay.

```sh
uv run --locked rock-paper-scissors watch --first fixed-rock --second mirror-last --rounds 20 --pace 0
uv run --locked rock-paper-scissors watch --first mirror-last --second counter-last --rounds 20 --pace 0
uv run --locked rock-paper-scissors watch --first counter-last --second fixed-rock --rounds 20 --pace 0
```

## Benchmark the application

Time the headless game, console and startup workloads and inspect the result. Choose a fresh output filename for each run.

```sh
uv run --locked matrix-benchmark --rounds 10000 --choices 3 --seed 42 --output my-rps-benchmark.pyperf.json
uv run --locked python -m pyperf show my-rps-benchmark.pyperf.json
```

For before-and-after comparisons and profiling commands, see the [benchmark guide](benchmarks/README.md).

## Development

The [workspace architecture](architecture.md) explains how the RPS app uses the game engine, policies and datasets. For the mechanics of a learner update or checkpoint, see the [policy and training architecture](docs/policy-architecture.md).

The [dataset architecture](docs/datasets-architecture.md) explains how training consumes recorded moves. Design proposals cover [remote policies](architecture.md#62-proposed-external-policy-default) and a [supervised next-move predictor](docs/policy-architecture.md#later-neural-predictor).

### Tests and quality checks

Run `uv run --locked pre-commit install` to enable the project hooks. The [development checks](docs/development.md) cover tests, linting, type checking, packaging and release smoke tests.

## Proposed features

- **Remote policies** would let a separate executable receive observations and return moves through a typed protocol.
- **A supervised next-move predictor** would learn an opponent's move distribution from recorded matches and choose a response using the payoff matrix.
