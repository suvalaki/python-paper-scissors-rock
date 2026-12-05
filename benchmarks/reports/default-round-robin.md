# Default policy round robin

Context matching finished first with 2,019 wins and a score of +1,557. SARSA scored +664 and Q-learning scored +500. Both learners started fresh for each match and could adapt during its 100 rounds.

The tournament used the packaged defaults and seed 42. All 16 policies played every other policy once in each seat, for 240 matches and 24,000 rounds. Each policy played 3,000 rounds. These standings describe this seed and match length.

| Rank | Policy | Wins | Losses | Draws | Score |
|---:|---|---:|---:|---:|---:|
| 1 | `context-matching` | 2,019 | 462 | 519 | +1,557 |
| 2 | `transition-response` | 1,626 | 627 | 747 | +999 |
| 3 | `counter-last` | 1,539 | 862 | 599 | +677 |
| 4 | `sarsa-standard` | 1,086 | 422 | 1,492 | +664 |
| 5 | `outcome-conditioned` | 1,399 | 813 | 788 | +586 |
| 6 | `q-learning-standard` | 923 | 423 | 1,654 | +500 |
| 7 | `recency-weighted` | 1,341 | 1,006 | 653 | +335 |
| 8 | `win-stay-lose-counter` | 1,128 | 812 | 1,060 | +316 |
| 9 | `windowed-frequency` | 1,225 | 986 | 789 | +239 |
| 10 | `cumulative-frequency` | 1,196 | 1,009 | 795 | +187 |
| 11 | `random` | 1,031 | 939 | 1,030 | +92 |
| 12 | `imitate-winner` | 307 | 647 | 2,046 | -340 |
| 13 | `mirror-last` | 131 | 554 | 2,315 | -423 |
| 14 | `fixed-rock` | 269 | 1,803 | 928 | -1,534 |
| 15 | `fixed-paper` | 310 | 2,008 | 682 | -1,698 |
| 16 | `fixed-scissors` | 288 | 2,445 | 267 | -2,157 |

## Win percentage by opponent

[![Win percentages for every built-in policy against each opponent, with both seats pooled.](default-win-percentages.svg)](default-win-percentages.svg)

Each cell counts 200 rounds. For example, Q-learning won **37%** of its rounds against fixed rock in this run. Draws explain why two opponents’ win percentages can add up to less than 100%.

[Per-match results](default-round-robin.json) include the seat order, seed and score for each fixture, plus the standings and full win-percentage matrix.

## Reproduce

From the repository root, use the learning group for the two adaptive policies. Use a fresh checkout or an empty user manifest to reproduce the packaged defaults.

```sh
uv run --locked --group learning rock-paper-scissors round-robin --policies fixed-rock,fixed-paper,fixed-scissors,random,mirror-last,counter-last,win-stay-lose-counter,imitate-winner,cumulative-frequency,windowed-frequency,recency-weighted,outcome-conditioned,transition-response,context-matching,sarsa-standard,q-learning-standard --rounds 100 --seed 42 --output artifacts/default-round-robin.json
```
