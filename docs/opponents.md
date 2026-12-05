# Choose an opponent

A policy chooses the next move. List the opponents, check how one is configured, then play it by ID:

```sh
uv run --locked rock-paper-scissors policies list
uv run --locked rock-paper-scissors policies show counter-last
uv run --locked rock-paper-scissors play counter-last
```

In the TUI, open **Policies** and press **Enter** on a row to inspect its strategy. From the details screen, press **P** to play against it or **W** to set up a match between policies.

<div align="center">

![Counter last move details, with its opening move, strategy and the Play and Watch buttons.](images/opponent-details.svg)

</div>

<div align="center">

| Built-in ID | How it chooses |
|---|---|
| `fixed-rock`, `fixed-paper`, `fixed-scissors` | Always plays the named gesture. |
| `random` | Samples a gesture uniformly each round. |
| `mirror-last`, `counter-last` | Copies or counters your previous move. |
| `win-stay-lose-counter`, `imitate-winner` | Both repeat their move after a win or draw. After losing, the first counters your move and the second copies it. |
| `cumulative-frequency` | Counts your moves and picks the best reply to those frequencies. |
| `windowed-frequency`, `recency-weighted` | Use your last 20 moves by default. The second gives more weight to recent moves. |
| `outcome-conditioned`, `transition-response` | Predict your next move from what you usually do after a particular outcome or gesture. |
| `context-matching` | Looks for repeated patterns in the moves of both players. Searches the last 100 rounds for patterns up to 3 rounds long that occurred at least twice. |
| `sarsa-standard`, `q-learning-standard` | Learn a fresh action-value table during the match. Both default to one round of history, learning rate 0.1, discount 0.9 and exploration probability 0.1. Use the learning group for adaptive play. |

</div>

The ten history-based rule policies open with rock and break equal reward scores in catalogue order. To see what a five-round frequency window does, override it for one match. To play a learner, include its dependencies:

```sh
uv run --locked rock-paper-scissors play --policy windowed-frequency -- --window 5
uv run --locked --group learning rock-paper-scissors play q-learning-standard --rounds 100
```

[Save a recipe](add-an-opponent.md) · [Policy-by-policy decision rules](../packages/policies/README.md#progression)
