# Play from the command line

Use `play` to choose an opponent and control the match. Enter a gesture or its number (`1` rock, `2` paper, `3` scissors). Enter `q` to quit.

## Pick an opponent

```sh
uv run --locked rock-paper-scissors policies list
uv run --locked rock-paper-scissors policies show counter-last
uv run --locked rock-paper-scissors play counter-last --rounds 5
```

Use an ID from the list, or quote the full display name. See [what each opponent does](opponents.md).

## Change match settings

<div align="center">

| Option | Effect |
|---|---|
| `--rounds 10` | Play ten rounds. The default is three. |
| `--forever` | Play until you quit. Use this in place of a round limit. |
| `--seed 42` | Repeat random choices with the same settings. An opponent's own seed takes precedence. |
| `--policy-manifest team-policies.toml` | Load extra named opponents for this run. |

</div>

## Change a strategy for one match

Put match options before `--` and strategy options after it. This plays ten rounds against an opponent that remembers your last five moves:

```sh
uv run --locked rock-paper-scissors play --rounds 10 --policy windowed-frequency -- --window 5
```

Run `uv run --locked rock-paper-scissors play --policy windowed-frequency -- --help` to see that strategy's settings. To reuse those settings, [save a named opponent](add-an-opponent.md).

## Watch two policies

```sh
uv run --locked rock-paper-scissors watch --first fixed-rock --second fixed-paper --rounds 20 --pace 0
```

Watch prints each move by default (`--log-level turns`). Add `--log-level results` for just the final score and match statistics. Use the [TUI Watch controls](policy-library.md#playing-and-watching) to pause and step through a match.

For a script, add `--format json`. Watch writes one JSON document when the match ends, containing both participants and their final statistics.

```sh
uv run --locked rock-paper-scissors watch --first fixed-rock --second counter-last --rounds 20 --pace 0 --format json
```

## Run a round robin

Use `round-robin` to compare named policies under the same match conditions. Each pair plays in both seat orders. Each repeat starts fresh policies with the next seed. Wins, losses and draws count individual rounds; standings are sorted by total score.

```sh
uv run --locked rock-paper-scissors round-robin --policies fixed-rock,mirror-last,counter-last --rounds 100 --repeats 3 --seed 42 --output artifacts/round-robin.json
```

This runs 18 matches. Below the standings, the matrix shows how often each row policy beat each column policy across both seats. Draws count towards the denominator. A dash means the policies did not play each other.

Use `--format json` to write one report to standard output, or `--output FILE` to save it while viewing the terminal results. Both JSON outputs contain `standings`, `fixtures` and `win_percentages`. For example, `win_percentages["counter-last"]["fixed-rock"]` is the percentage of rounds Counter last won against Always rock. A self-match is `null`. Use a fresh output filename for each run. Each entrant must be available in both seats.

To enter your own policy, load its TOML before the command. With the [example manifest](policy-library.md) saved as `team-policies.toml`, run:

```sh
uv run --locked rock-paper-scissors --policy-manifest team-policies.toml round-robin --policies only-paper,fixed-rock,mirror-last
```

For individual moves and rewards from two fixed-parameter policies, use the [policy trajectory dataset](../apps/rock-paper-scissors/datasets/policy-trajectories/README.md).
