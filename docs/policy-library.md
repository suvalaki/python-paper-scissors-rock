# Use the policy library

A policy is a strategy for choosing a move. The CLI and TUI share the same named opponents. Use the [opponent list](opponents.md) to pick one or [add an opponent](add-an-opponent.md) to save your own.

## Named policies and user configuration

Each saved opponent has an ID, a display name and settings. For example, save the following as `team-policies.toml` to define an opponent that always plays paper:

```toml
schema_version = 1

[[policies]]
id = "only-paper"
label = "Always play paper"
[policies.configuration]
kind = "fixed"
choice = "paper"
```

Try the file for one match:

```sh
uv run --locked rock-paper-scissors play only-paper --policy-manifest team-policies.toml
```

The game loads the built-ins first. Later files can replace an opponent with the same ID. The default user file is `policies.local.toml`. Saved table paths are relative to the TOML file that contains them. Use `policies show ID` to see which settings won.

## Playing and watching

In the TUI, **Play** lets you choose your moves. Press **W** from the home screen to set up **Watch**. Choose both policies, set the pace, then press **F5** to start.

<div align="center">

![Watch setup with Mirror last move and Counter last move selected, duration controls and a pace slider.](images/watch-setup.svg)

</div>

To skip setup and start this match directly:

```sh
uv run --locked rock-paper-scissors-tui watch --first mirror-last --second counter-last --forever --pace 0.5
```

Press **Space** to pause or resume, **N** to advance one round while paused, or **Esc** to stop. Pace is seconds between rounds. A pace of zero runs at full speed.

## Statistics and recent history

The history shows each player's move and the result of the round. The statistics panel tracks scores, wins, losses, draws, move counts and streaks. A win rate is wins divided by all completed rounds, including draws. Long matches show only recent history while totals cover the whole match.

## Viewing benchmark reports

Open **Benchmark Reports** in the TUI, or inspect a saved report in the CLI:

```sh
uv run --locked rock-paper-scissors benchmarks show benchmarks/reports/training.pyperf.json
```

To produce a report, see the [benchmark guide](../benchmarks/README.md).
