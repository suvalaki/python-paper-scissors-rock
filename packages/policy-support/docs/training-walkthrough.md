# Training and saving a tabular policy

This walkthrough follows a policy from configuration through training, serialization,
deserialization and use in a game. It explains the shared library boundaries using
the concrete RPS SARSA command as an example. The same artifact format and training
driver serve Q-learning. The supported domain is finite-history matrix games;
other policy families do not automatically share this table representation.

## When learning happens

<div align="center">

| Workflow | Initial learned state | When values change | Persistence |
|---|---|---|---|
| Interactive `play ... sarsa` | A fresh, zero-initialized table on each CLI launch | During completed gameplay rounds | No automatic save |
| Explicit `rps-sarsa-train train` | A fresh learner | During simulated training rounds | Writes the requested outputs after a successful run |
| `rps-sarsa-train resume` | A validated training checkpoint | During additional training rounds | Writes the requested continuation outputs |
| Interactive `play ... frozen-sarsa --path ...` | A validated exported table | Values remain fixed; game history still advances | Reads the table without changing its file |

</div>

Starting the game does not start an offline training job. The current play CLI
offers a fresh adaptive learner or a loaded frozen table. It does not expose
loading a pretrained learner and continuing to adapt it interactively. Programmatic
snapshot/restore and adaptive evaluation are separate capabilities.

## What each component owns

<div align="center">

| Component | Responsibility |
|---|---|
| `policy-support` | Typed history/state/table contracts, compatibility metadata, inference artifact encoding and validation. Its core has no training or Torch dependency. |
| Reusable SARSA / Q-learning policy packages and `skrl-policy-support` | Policy construction and the learning backends reused by gameplay and training. |
| `policy-training` | Experiment assembly, the segment driver, evaluation, checkpoint restore and output orchestration. |
| `rps-sarsa-policy` | SARSA-specific RPS command and experiment settings, defaults, optional entry point and resume checks. |
| RPS game definition and policy support | Concrete choices, rewards and shared game settings/defaults. |
| RPS console/TUI application | Game configuration and views, including choosing a frozen policy to play against. |

</div>

The SARSA-specific training entry point passes its settings type to the shared
Pydantic Settings/CliApp runner. It does not implement a second training loop.
See [policy training ownership](../../../docs/policy-architecture.md) for the
package layout and dependency direction.

<div align="center">

```mermaid
flowchart TD
    Command[Policy-specific command and settings] --> Trainer[Shared experiment and segment driver]
    Trainer --> Backend[Reusable learning backend]
    Backend --> Snapshot[Validated learner snapshots]
    Snapshot --> Checkpoint[Resumable training checkpoint]
    Snapshot --> Table[Portable inference table]
    Trainer --> Report[Training report]
    Checkpoint --> Restore[Validate and restore a new experiment]
    Restore --> Trainer
    Table --> Load[Validate and construct a frozen policy]
    Load --> Game[Console or TUI gameplay]
```

</div>

## 1. Configure and start a training run

Run the examples from the repository root. The locked `learning` dependency group
includes the optional training dependencies. Generated files go under the ignored
`artifacts/` directory; they are not maintained game definitions or source files.

```console
uv run --locked --group learning rps-sarsa-train train --segments 10 --table artifacts/sarsa/table.json --checkpoint artifacts/sarsa/checkpoint.json --report artifacts/sarsa/training.json
```

With no command-line or environment overrides, this concrete command supplies:

<div align="center">

| Setting | Default |
|---|---|
| Game | Standard RPS catalogue and reward matrix |
| Learner | SARSA, in the second player position |
| Segment length | 100 rounds |
| Opponent schedule | Alternate fixed-rock and mirror-last, one opponent per segment |
| Learning configuration | History length 1, learning rate 0.1, discount 0.9, epsilon 0.1, float32 values |
| Experiment seed | 17 |

</div>

The example requests 10 segments, giving 1,000 training rounds. A **segment** is a
bounded simulated match. The learner retains its values and random-generator
state across segments; the environment, match history and scheduled opponent are
fresh for each segment.

Pydantic validates the typed experiment, catalogue, rewards, allocation bounds and
output paths before training. `--experiment` accepts a typed JSON configuration;
the policy-owned union distinguishes opponent, self-play and dataset experiments.
The generic `policy-train` command requires an explicit game configuration rather
than assuming RPS. See the [training command reference](../../policy-training/README.md#commands)
and [dataset training](../../../docs/datasets-architecture.md) for other configurations.

## 2. Collect rounds and update the learner

The shared trainer constructs an `Experiment` and its participant plan. For the
default opponent experiment, the plan owns one persistent SARSA backend and builds
the next scheduled opponent at each segment boundary.

Each segment has one `SegmentDriver` controlling one matrix environment through
the existing integration adapters. For each round it:

1. Observes the same completed game state for both players.
2. Obtains both actions and advances the environment once.
3. Delivers each player's completed sample to its actor once.
4. Updates the learner through its existing backend; a policy actor receives its
   own feedback lifecycle instead.

There is no second updater applying the learning rule through feedback as well as
through the learner actor. The segment round limit ends a match context while
retaining learned values. It preserves the continuing objective's bootstrap at a
round limit; true environment termination suppresses bootstrap.

After all requested segments finish successfully, the trainer takes snapshots at
a healthy segment boundary. A failed or interrupted run does not automatically
save a partially completed segment or replay uncertain updates.

## 3. Serialize the three outputs

Serialization converts declared typed data into UTF-8 JSON. It does not pickle a
live Python policy, environment or Torch object.

<div align="center">

| Output | What is saved | Intended reader |
|---|---|---|
| `table.json` | The selected primary learner's values, visits and compatibility/learner metadata | Frozen gameplay or evaluation |
| `checkpoint.json` | Experiment configuration, next segment and every persistent learner's table, update count and owned RNG state | Exact training continuation |
| `training.json` | Configuration, versions, segment rewards and learner update/coverage statistics | Inspection and comparison |

</div>

The table is an inference artifact, not a full resumable experiment. A self-play
checkpoint includes both learners, while its table export selects the configured
primary player. Dataset configuration and provenance follow the rules in the
[dataset training guide](../../../docs/datasets-architecture.md#checkpoints-and-commands).

The shared inference JSON format is `matrix-inference-v1`:

<div align="center">

| Top-level field | Meaning |
|---|---|
| `format` | Versioned inference format identifier |
| `metadata` | Ordered actions and codec identity, reward matrix/tolerance, player/payoff convention, history encoder/schema, table layout/precision and objective/discount |
| `algorithm` | Declared SARSA or Q-learning identity |
| `parameters` | Learning rate and epsilon used by the producer |
| `versions` | Producer versions for skrl, Torch, backend support and policy support |
| `values` | State-by-action value rows |
| `visits` | State-by-action visit-count rows |

</div>

[InferenceArtifact](../src/policy_support/artifacts/models.py) is the typed in-memory
model. [encode_table / decode_table](../src/policy_support/artifacts/tables.py) own
the shared wire format; [metadata encoding](../src/policy_support/artifacts/metadata.py)
owns compatibility fields. Both policy packages use these same functions.
Adding a new algorithm requires reviewing the declared algorithm and metadata
contracts, not just changing the JSON identifier.

`matrix-training-checkpoint-v1` wraps inference artifacts with trainer version,
experiment configuration, next segment, update counts and base64-encoded CPU RNG
bytes. Checkpoint serialization belongs to
[policy-training](../../policy-training/src/policy_training/checkpoints.py), rather
than the framework-free support library.

Output directories are created after training. The trainer writes the checkpoint
first, then the table, then the report. Each file uses an atomic replacement; the
three writes are not a single transaction. The checkpoint is authoritative for
resume. If a later write fails, it can coexist with an older table or report. Keep
the three output paths distinct and choose new destinations when preserving runs.

## 4. Deserialize a table and play against it

```console
uv run --locked rock-paper-scissors play --rounds 20 frozen-sarsa --path artifacts/sarsa/table.json
```

Pydantic derives `--path` and the allocation-limit options from
[TableArtifactSettings](../src/policy_support/settings/artifacts.py).
`RpsFrozenSarsaPolicySettings` binds the action type to the game's `Gesture`;
the reusable
[FrozenSarsaPolicyBuilder](../../policies/sarsa-policy/src/sarsa_policy/frozen_builder.py)
loads the table, checks its algorithm and constructs the frozen policy.

Deserialization reads bounded UTF-8 JSON and reconstructs validated typed data:

1. Reject oversized files, excessive nesting, duplicate keys and unknown fields.
2. Verify the format version, codec, exact action order, metadata, numeric values,
   visit counts, table dimensions and allocation limits.
3. Require the SARSA algorithm for the frozen-SARSA command.
4. At game start, compare the artifact's full game/player metadata with the actual
   session before using its values.

Compatibility includes the reward matrix, player position, history encoding,
precision and discounted objective. Renaming actions or editing metadata does not
make an incompatible table suitable for another game or player. The default RPS
training position matches the console opponent's second-player position; other
games or positions need a matching application/engine setup.

The frozen policy chooses greedily from the saved values. It still tracks match
history through feedback, but does not update the value table. Loading it requires
neither the trainer nor Torch/skrl. Producer versions are recorded for inference;
exact producer-version matching is a stricter requirement of checkpoint resume.
The TUI accepts the same policy configuration at launch; there is currently no
interactive file picker.

## 5. Evaluate the exported table

```console
uv run --locked --group learning rps-sarsa-train evaluate-frozen --table artifacts/sarsa/table.json --report artifacts/sarsa/evaluation.json
```

This reads the table and runs held-out simulated sessions without changing its
values. Default held-out seeds are 101, 102 and 103. The evaluation configuration
must match the source algorithm, parameters and game metadata; repeat any relevant
training overrides when evaluating a customized run. Evaluation does not modify
the source table or replace its checkpoint.

`evaluate-adaptive` is a separate experiment: each held-out session starts with the
same exported values, then may learn in its private copy. It is not an exact
training resume or a pretrained-adaptive option in the interactive play CLI.

## 6. Deserialize a checkpoint and continue training

```console
uv run --locked --group learning rps-sarsa-train resume --source artifacts/sarsa/checkpoint.json --segments 5 --table artifacts/sarsa/resumed-table.json --checkpoint artifacts/sarsa/resumed-checkpoint.json --report artifacts/sarsa/resumed-training.json
```

The shared checkpoint loader validates the recorded configuration, inference data,
trainer/producer versions, update counts and random state. It constructs and
restores a new local experiment before returning it. The SARSA command then checks
that the restored experiment conforms to its policy-specific schema before
starting updates or writing outputs; it rejects a Q-learning checkpoint.

The continuation retains learned values, counts, RNG and the next segment index.
It runs **five additional segments** here, then writes the new three outputs. With
the preceding defaults, that is 1,500 total rounds. Scheduled opponents are
reconstructed from their recorded configuration and derived seeds. Exact resume
requires matching trainer/producer versions and healthy completed segment
boundaries. Mid-segment continuation is not supported.

## Following the implementation

<div align="center">

| Step | Entry point or shared implementation |
|---|---|
| Policy-specific command | [RPS SARSA training CLI](../../../apps/rock-paper-scissors/policies/sarsa-policy/src/rps_sarsa_policy/training/cli.py) and [settings](../../../apps/rock-paper-scissors/policies/sarsa-policy/src/rps_sarsa_policy/training/settings.py) |
| Typed parsing and dispatch | [Shared CLI](../../policy-training/src/policy_training/cli.py) |
| Experiment and round collection | [Experiment](../../policy-training/src/policy_training/experiment.py) and [SegmentDriver](../../policy-training/src/policy_training/collection.py) |
| Output order | [Training application](../../policy-training/src/policy_training/application.py) |
| Inference serialization/deserialization | [Tables](../src/policy_support/artifacts/tables.py), [metadata](../src/policy_support/artifacts/metadata.py) and [file I/O](../src/policy_support/artifacts/files.py) |
| Checkpoint serialization/deserialization | [Checkpoints](../../policy-training/src/policy_training/checkpoints.py) |

</div>

For another compatible matrix game, supply its ordered catalogue, rewards,
opponents and learner settings to the generic trainer, then use a compatible
application or the engine API for play. Programmatic inference artifacts preserve
`ActionT` through `InferenceArtifact[ActionT]` and an injected `ActionCodec[ActionT]`;
the current file CLI uses textual/StrEnum actions. The shared support library does
not import the RPS example or acquire a dependency on the training application.
