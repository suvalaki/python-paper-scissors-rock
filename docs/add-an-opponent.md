# Add an opponent

Give an opponent a name to use it in Play or Watch. You can save your own settings, import a file from another player, or load a trained policy.

In the TUI, press **N** for **New policy**. Choose **Windowed frequency**, set its window to **5**, and give it the ID `last-five`. Select **Preview** to check the settings, then **Save**.

<div align="center">

![New policy form filled in with the ID last-five, label Last five moves and a five-move window.](images/new-policy.svg)

</div>

**Configure a built-in strategy.** Preview an opponent that remembers five moves, save it, then check its settings:

```sh
uv run --locked rock-paper-scissors policies preview --id last-five --label "Last five moves" windowed-frequency --window 5
uv run --locked rock-paper-scissors policies create --id last-five --label "Last five moves" windowed-frequency --window 5
uv run --locked rock-paper-scissors policies show last-five
```

**Import a shared manifest.** Given a TOML file from another player, validate it to see which IDs it adds or replaces before importing it:

```sh
uv run --locked rock-paper-scissors policies validate team-policies.toml
uv run --locked rock-paper-scissors policies import manifest team-policies.toml
```

**Import a trained opponent.** After [training SARSA](train-a-policy.md#sarsa), load its saved table and play against it:

```sh
uv run --locked rock-paper-scissors policies import table artifacts/sarsa/table.json --id trained-sarsa --label "Trained SARSA"
uv run --locked rock-paper-scissors play trained-sarsa --rounds 10
```

The default writable manifest is `policies.local.toml`. An existing ID replaces the whole recipe. See the [example TOML file](policy-library.md#named-policies-and-user-configuration).
