"""Train and evaluate a registered actor-critic policy."""

import hashlib
import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

import torch
from pydantic import JsonValue

from actor_critic_policy.config import TrainingConfig
from actor_critic_policy.torch.network import ActorCritic
from neural_policy_support.compatibility import require_input_identity
from policy_training.neural.checkpoint import (
    ModelSpec,
    load_checkpoint,
    save_checkpoint,
)
from policy_training.neural.tasks import Experiment, ppo_task, resolve_task
from policy_training.neural.training import (
    EvaluationResult,
    TrainingSummary,
    evaluate,
    train,
)


def make_experiment(identifier: str) -> Experiment:
    return resolve_task(identifier).experiment()


@dataclass(frozen=True)
class RunReport:
    run: str
    seed: int
    window: int
    model: ModelSpec
    config: TrainingConfig
    splits: dict[str, JsonValue] | None
    training: TrainingSummary
    validation_seed: int
    validation: EvaluationResult
    test_seed: int
    test: EvaluationResult
    test_ablation: EvaluationResult | None
    checkpoint_sha256: str
    torch_version: str
    algorithm: Literal["ppo"] = "ppo"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _restore_verified(
    path: Path, source: ActorCritic, spec: ModelSpec, metadata: dict[str, str]
) -> ActorCritic:
    restored, restored_spec, restored_metadata = load_checkpoint(path)
    if restored_spec != spec or restored_metadata != metadata:
        raise ValueError("checkpoint configuration changed on reload")
    original_state = source.state_dict()
    restored_state = restored.state_dict()
    if original_state.keys() != restored_state.keys() or any(
        not torch.equal(tensor, restored_state[name])
        for name, tensor in original_state.items()
    ):
        raise ValueError("saved policy weights differ from training")
    return restored


def run_experiment(
    run: str, output: Path, config: TrainingConfig, width: int | None = None
) -> RunReport:
    task = ppo_task(run)
    experiment = task.experiment()
    torch.set_num_threads(1)
    torch.manual_seed(config.seed)
    spec = replace(task.model, width=task.model.width if width is None else width)
    model = task.build(spec.width)
    summary = train(model, experiment.train, config)
    validation_seed = config.seed + 10_000_000
    validation = evaluate(
        model, experiment.validation, summary.majority_action, validation_seed
    )
    test_seed = config.seed + 20_000_000
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as directory:
        checkpoint = Path(directory) / f"{run}.pt"
        metadata = {
            "run": run,
            "window": str(task.window),
            "majority_action": str(summary.majority_action),
            "test_seed": str(test_seed),
        }
        if experiment.splits is not None:
            metadata["sessions_sha256"] = experiment.splits.fingerprint
        if experiment.input_identity is not None:
            metadata["input_identity"] = experiment.input_identity
        if experiment.data_identity is not None:
            metadata["dataset_identity"] = experiment.data_identity
        save_checkpoint(checkpoint, model, spec, metadata)
        restored = _restore_verified(checkpoint, model, spec, metadata)
        test = evaluate(restored, experiment.test, summary.majority_action, test_seed)
        if test != evaluate(model, experiment.test, summary.majority_action, test_seed):
            raise ValueError("reloaded policy produced different test results")
        report = RunReport(
            run,
            config.seed,
            task.window,
            spec,
            config,
            experiment.splits.report() if experiment.splits else None,
            summary,
            validation_seed,
            validation,
            test_seed,
            test,
            evaluate(
                restored,
                experiment.ablation_test,
                summary.majority_action,
                test_seed,
            )
            if experiment.ablation_test is not None
            else None,
            _digest(checkpoint),
            str(torch.__version__),
        )
        report_path = checkpoint.with_suffix(".json")
        report_path.write_text(
            json.dumps(asdict(report), indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        checkpoint.replace(output / checkpoint.name)
        report_path.replace(output / report_path.name)
    return report


def evaluate_named_policy(identifier: str) -> EvaluationResult:
    with ppo_task(identifier).checkpoint() as path:
        return evaluate_checkpoint(path, identifier)


def evaluate_checkpoint(path: Path, expected: str | None = None) -> EvaluationResult:
    torch.set_num_threads(1)
    model, spec, metadata = load_checkpoint(path)
    run = metadata["run"]
    if expected is not None and run != expected:
        raise ValueError("packaged checkpoint belongs to a different policy")
    task = ppo_task(run)
    if replace(task.model, width=spec.width) != spec:
        raise ValueError("checkpoint architecture does not match its task")
    experiment = task.experiment()
    require_input_identity(
        experiment.input_identity,
        metadata.get("input_identity"),
        task.legacy_input_identity,
    )
    if (
        "dataset_identity" in metadata
        and metadata["dataset_identity"] != experiment.data_identity
    ):
        raise ValueError("dataset fingerprint differs from the consumed examples")
    if (
        experiment.splits is not None
        and metadata["sessions_sha256"] != experiment.splits.fingerprint
    ):
        raise ValueError("dataset fingerprint differs from the training snapshot")
    return evaluate(
        model,
        experiment.test,
        int(metadata["majority_action"]),
        int(metadata["test_seed"]),
    )
