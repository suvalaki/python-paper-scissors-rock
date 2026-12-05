# Neural policies and dataset bindings

The existing RPS application is the composition root. It owns concrete dataset
recipes, named policy configurations, action mappings and trained artifacts.
Reusable providers and policies do not import the app or a particular ticker.
There is no ticker-support package, Apple-specific policy distribution, separate
Torch backend distribution or additional application.

## Package ownership

<div align="center">

| Owner | Responsibility |
|---|---|
| `dataset-support` | Typed numeric/text schemas, feature columns, presence masks, timestamps, immutable histories, provenance and driver-owned outcome records. |
| `datasets/daily-market-news` | Price/news ingestion and causal news alignment. |
| `datasets/market-direction-examples` | Reusable transforms into named historical observations and separate next-direction targets. No tokenization, tensors, rewards or experiment splits. |
| `neural-policy-support` | Framework-free inference, input-encoder and contextual-policy contracts; explicit field projections, missing-value strategies and deterministic tokenization. |
| `neural_policy_support.torch` | Optional tensor conversion, embeddings, Fourier/RoPE encoders, towers and frozen inference. |
| `actor-critic-policy` / `deep-q-policy` | Their own configuration, lazy builders and optional `torch` subpackages containing networks and learners. DQN also owns its replay buffer. |
| `game-pettingzoo.prediction` | Generic recorded episodes with injected input projection and reward rules. Matrix rewards reuse engine rules; prediction accuracy is a separate strategy. |
| `policy-training` | Chronological splits, collection, optimization scheduling, evaluation, checkpoints and reports. |
| RPS app datasets and policies | Source recipes, field selections, named model configurations, checkpoint resources and input/action bindings. |

</div>

An AAPL checkpoint is an artifact trained on a particular dataset, not a distinct
policy implementation. Another ticker can use the same policy and input schema
through another app-owned dataset configuration.

## Dependency direction

Arrows mean “depends on”; dotted edges require a selected optional capability.

<div align="center">

```mermaid
flowchart TD
    App["RPS app: configurations and bindings"] --> Data["Reusable dataset providers"]
    App --> Policies["Generic PPO / DQN policies"]
    App -. training .-> Train["policy-training"]
    Data --> DS["dataset-support"]
    Policies --> NS["neural-policy-support"]
    NS --> DS
    NS --> Engine
    Policies -. torch extra .-> Models["Their own torch modules"]
    Models --> Shared["neural_policy_support.torch"]
    Train --> Adapter["PettingZoo recorded adapter"]
    Train --> DS
    Adapter --> DS
    Adapter -. prediction extra .-> NS
    DS --> Engine["game-engine contracts"]
```

</div>

Base imports and settings require no Torch, NumPy, skrl or environment integration.
`neural-policy-support[torch]` supplies the optional numerical dependencies;
`actor-critic-policy[torch]` and `deep-q-policy[torch]` select their corresponding
implementations. Deferred imports keep the other algorithm and unused encoders
unloaded. Frozen RPS/context inference does not import the trainer or PettingZoo.

## Data and prediction flow

A provider publishes named numeric/text fields with units, shape, presence and
availability information. Market observations use only completed earlier sessions
and eligible news. Date-only news becomes usable after its publisher-local date
ends. The dataset can build an inference context before the future target exists.

`PredictionExample[ObservationT, TargetT]` separates the permitted observation,
post-outcome successor, target and decision/target timestamps. The recorded driver
keeps outcomes private until a step commits. It rejects overlapping outcome timing
that would reveal an unresolved prior target at the next decision.

The app selects fields through `InputSettings` and `ContextProjection`. Required
numeric fields reject missing data; `MaskedNumeric` explicitly adds an indicator
channel and configured fill. Text remains raw in the dataset and is tokenized by
the shared encoder. Field ordering, units, tokenizer version and objective form
the compatibility identity. Adding unselected fields preserves compatibility;
changing selected units/order requires compatible weights or retraining.

`ContextualPolicy` implements the ordinary engine policy interface. Its delegate
receives `DecisionInput(game, context)` while existing policies continue to consume
the ordinary RPS observation. Repeated choices use the same context; only the
engine's completed-round count selects the next context. No extra fields are
inserted into the scalar engine state.

`watch-context` uses the existing RPS runtime: a recorded direction maps explicitly
to an opponent gesture, and a forecast maps to its configured RPS response. The
engine computes actual matrix rewards. Direct directional forecasting instead
uses the generic accuracy reward strategy. Both use the same reusable data and
model components.

## Experiments and artifacts

The trainer owns configurable chronological target partitions (defaults: 70%
training, 15% validation, remaining test). Dataset providers never choose splits.
All seven existing runs retain their IDs, packaged weights and held-out results.
App-owned TOML catalogues are discovered through metadata-only task catalogues;
adding a named configuration does not require a new policy class or distribution.

New checkpoints record selected input compatibility and consumed-example identity,
in addition to source provenance. Registered legacy weights are pinned to their
explicit known input layouts. Reproduction checks validate the experiment data;
frozen inference may consume another dataset with a compatible selected schema.
Neural checkpoints export inference weights, not optimizer/replay resume state.
Tabular resume behavior remains unchanged.

See the [usage guide](train-market-rl.md), [dataset architecture](datasets-architecture.md)
and [held-out report](../benchmarks/reports/market-rl/README.md). The AAPL results
remain below the flat-direction baseline; the package structure makes no claim
that a ticker or additional text necessarily improves predictions.
