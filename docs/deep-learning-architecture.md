# Deep learning package boundaries

Neural policies extend the existing game and training commands. The engine stays
standard-library-only; a ticker or news source is a dataset, not another app.

## Ownership and dependency direction

Arrows below mean “depends on.” Optional edges become active only for the selected
capability.

<div align="center">

```mermaid
flowchart TD
    App["Existing RPS CLI/TUI"] --> RPS["RPS PPO/DQN bindings and weights"]
    RPS --> Policies["actor-critic-policy / deep-q-policy"]
    RPS --> Domain["RPS definition and feature binding"]
    Domain --> Contracts["neural-policy-support: typed Python features"]
    Policies --> Contracts
    Policies -. torch extra .-> Algorithms["torch-ppo-backend / torch-dqn-backend"]
    Algorithms --> Tensors["torch-policy-backend: tensors, encoders, inference"]
    Tensors --> Contracts
    Train["Existing policy-training CLI"] -. neural extra .-> Algorithms
    Instances["Named AAPL policies and weights"] -. training extra .-> Train
    Instances -. training extra .-> Task["ticker-support: observations and rewards"]
    Task -. training extra .-> Train
    Instances -. training extra .-> Data["aapl-market-news dataset instance"]
    Data --> Provider["daily-market-news provider"]
    Provider --> Dataset["dataset-support and engine history contracts"]
```

</div>

`neural-policy-support` defines generic inference, owned immutable feature windows,
model identities and optimization settings. It has no numerical dependencies.
The separate Torch packages own networks, conversion, optimization, replay and
frozen inference. Generic policy packages expose configuration and lazy builders.
Concrete bindings own action meanings, observation layout, named configuration
and trained weights. Generic libraries do not depend on those concrete bindings.

PPO and DQN are separate backend implementations. Their PyTorch implementations
extend the existing skrl tabular path; tabular SARSA and Q-learning still use the
published skrl update lifecycle. The neural collector uses the PettingZoo Parallel
contract directly for masked numeric and text observations. This is an explicit
neural backend decision, not a change to the scalar engine or tabular bridge.

## Selection and imports

Importing policy configuration, reading named catalogues, building datasets or
showing trainer help imports no Torch, NumPy, skrl, or neural backend. The public
builders import their selected backend inside the construction call. Encoder
selection imports only the requested implementation. DQN training does not
import PPO or skrl. These properties are tested with forbidden-import finders in
fresh interpreters, in addition to distribution dependency checks.

Base RPS installation includes the lightweight settings for both pretrained
opponents and reports the missing inference extra when needed. Neural inference
requires the selected Torch backend, but does not import the trainer, a market
dataset, or environment integrations. The trainer selects `tabular` and `neural`
extras independently. The workspace `learning` group selects both for full checks.

## Datasets, features and learning

`daily-market-news` produces a typed
`DatasetArtifact[MarketSession, MarketDatasetProvenance]` through engine history
contracts. `aapl-market-news` supplies packaged CSVs, source links, time zones and
a conservative news cutoff. There is no downloaded data or network request during
training or replay. A different ticker supplies another provider configuration or
dataset instance; the model and trainer stay reusable.

The ticker task snapshots records, hashes their full consumed content and splits
chronologically by target date. Only completed earlier bars and eligible earlier
news enter an observation. A date-only release becomes available after its entire
publisher-local date ends, then joins one eligible trading interval. The task
predicts down/flat/up and scores that forecast. RPS playback instead supplies an
opponent gesture and earns fresh matrix-game rewards against the live choice.

Numeric Transformer encoders apply Fourier features to values and elapsed
calendar time. News fusion learns token embeddings. The two-tower model separately
encodes numeric history and ordered text, with rotary positions in the text tower.
Masks exclude padding and unavailable periods. Causal attention, calendar gaps,
token order, empty news and gradients are checked behaviorally.

One collector advances each environment. PPO updates from sampled reward traces.
DQN stores owned transitions, samples its bounded replay buffer, and synchronizes
an independent target network. Truncations retain their real final observation
for bootstrapping; true termination suppresses it. Frozen inference copies learned
parameters, disables gradients and chooses catalogue-order argmax ties.

## Artifacts and evidence

Named policy packages own seven trained state dictionaries. The shared trainer
writes a weights-only CPU checkpoint and JSON report, then reloads the checkpoint
and verifies decisions against the source model. Replay checks task architecture,
policy identity and dataset digest. Neural artifacts are inference exports;
optimizer/replay state and exact neural-training resume are not implemented.
Existing tabular resume guarantees remain specific to tabular checkpoints.

The [results](../benchmarks/reports/market-rl/README.md) retain source provenance,
training settings, chronological partitions, baselines, frozen held-out scores
and news ablations. All seven original runs are retrainable through the installed
shared CLI. Forecast results describe one historical AAPL sample and one seed;
they do not establish a news advantage or trading profitability.
