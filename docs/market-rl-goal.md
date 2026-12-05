# Goal: trained policies for increasingly rich observations

Use the same three-action interface to learn first from play, then from a ticker's price history, and finally from price history and ticker news. Each stage must produce a reloadable policy and an evaluation on observations withheld from training.

<div align="center">

| Stage | Depends on | Task | Evidence of completion |
|---|---|---|---|
| 1 | Released game | Train a PyTorch actor-critic on the PettingZoo RPS interface against a predictable opponent. | A fresh episode, decoded actions, and a checkpoint that reproduces the evaluated policy. |
| 2 | Historical price source | Define a single-ticker task with a fixed cutoff for each decision and a three-way next-close target. | Source and date provenance, chronological splits by target date, and tests for time alignment. |
| 3 | 1, 2 | Reuse the trainer for a numeric baseline and a numeric Transformer with Fourier features for values and time. | Two price-only policies scored on the same held-out dates as simple decision rules. |
| 4 | 2 | Associate ticker news with the period in which it became available. | Source links, explicit treatment of imprecise timestamps, empty periods, and a causal join test. |
| 5 | 3, 4 | Fuse learned news embeddings with numeric observations. | A news-aware checkpoint evaluated on the same splits and labels. |
| 6 | 5 | Encode numeric history and text separately, using rotary position embeddings for ordered text features. | A two-tower checkpoint and a comparison with the simpler models. |
| 7 | 1–6 | Replay saved policies, inspect baselines and report held-out results. | Commands, metrics, distributed artifacts, and documented limitations. |

</div>

The data and model components can progress independently once they agree on tensor shapes and cutoff semantics. Evaluation uses the same action meanings, windows, and target dates within each task. Model selection uses only training and validation periods. The market reward measures a directional forecast. Trading returns would require a separate execution and cost model.

## Outcome

All seven stages produced their evidence. The [result table](../benchmarks/reports/market-rl/README.md) links seven frozen policies and their held-out scores. Two DQN policies provide a value-based comparison alongside the five PPO policies. Each named instance registers its task with the shared policy trainer and ships its frozen weights in its policy package. The [training guide](train-market-rl.md) shows how to replay the reported evaluations.
