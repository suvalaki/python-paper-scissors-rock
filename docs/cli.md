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

| Option | Effect |
|---|---|
| `--rounds 10` | Play ten rounds. The default is three. |
| `--forever` | Play until you quit. Use this in place of a round limit. |
| `--seed 42` | Repeat random choices with the same settings. An opponent's own seed takes precedence. |
| `--policy-manifest team-policies.toml` | Load extra named opponents for this run. |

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

The CLI prints the moves and final score. Use the [TUI Watch controls](policy-library.md#playing-and-watching) to pause and step through a match.
