# Rock Paper Scissors

Play rock, paper, scissors in your terminal, or take a seat in the audience and watch two policies play each other. Opponents range from “always rock” to SARSA and Q-learning agents that learn as they play.

Rock, Paper, Scissors as a game is analogous to any choice game and so implementation of engine and AI take the approach of a generic reward game. This enables to the project to use RPS as an indicative front end while still scaling past that to the complerte class of learning problems associated with discrete state-action choices. Specifically one interesting analogue is to take any numeric time series event and supply reward functions for features over that dataset. This simplifies and generalises the definition of AI and data collection to the whole problem class. 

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

<div align="center">

| Feature | Try it |
|---|---|
| Choose from 16 built-in opponents and inspect their settings. | [Opponent catalogue and defaults](docs/opponents.md) |
| Play a fixed number of rounds or keep going until you exit. Follow the score, move history, win rates and streaks as the match unfolds. | [Match statistics](docs/policy-library.md#statistics-and-recent-history) |
| Create a named opponent, import a shared TOML recipe, or register a trained table for frozen play. | [Add an opponent](docs/add-an-opponent.md) |
| Train a tabular learner, evaluate it on held-out matches, and play against the exported policy. | [Train SARSA](docs/train-a-policy.md#sarsa) · [Train Q-learning](docs/train-a-policy.md#q-learning) |
| Train against a repeatable sequence of moves, test on later moves, then play against the trained opponent. | [Try a dataset](docs/try-a-dataset.md) |
| Measure headless and console performance, compare runs, and inspect saved reports. | [Benchmark commands](benchmarks/README.md) |

</div>

## Run a three-policy round robin

Each pair plays twice, swapping seats. The table ranks policies by total score across all rounds.

```sh
uv run --locked rock-paper-scissors round-robin --policies fixed-rock,mirror-last,counter-last --rounds 20
```

[Use your own TOML policies](docs/cli.md#run-a-round-robin) or [see the standings for all 16 built-in opponents](benchmarks/reports/default-round-robin.md).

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

- **Storage Instances** for saving game state between sessions into actual instances: Postgres, Arrow, ect. Involves an integration layer between storage and datasets. 
- **Remote policies** would let a separate executable receive observations and return moves through a typed protocol. Allows for runtime decoupling - we can have the policies be heavier than the runner. 
- **A supervised next-move predictor** would learn an opponent's move distribution from recorded matches and choose a response using the payoff matrix.
- **Baseline transformer inference policies** agentic or decision models served via structured outputs (as internal agents or otherwise) can act as policies directly; benefiting from their pre-existing weights and learning layers. Inference over these using llama-cpp or otherwise can be used as an internal serving architecture for adaptor driven policies. 
- **Custom model architecture** transaction-transformers with dedicated heads for external data sources. For example multi-tower encoders for both text and history ingestion. In a stock market situation you can imagine text stream embeddings being delivered via a MLP into the policy prediction head. 
- **More datasets** to extend the problem to new domains implicitly. For example stock market + news + correlated stocks feeding the up-down-stay decision which is an rps analogue.