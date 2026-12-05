"""Train, freeze and independently replay value-based policy comparisons."""

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from pydantic import JsonValue

from deep_q_policy.torch.learner import DqnConfig
from neural_policy_support.compatibility import require_input_identity
from policy_training.neural.tasks import dqn_task
from policy_training.neural.training import (
    EvaluationResult,
    TrainingSummary,
    evaluate_decisions,
)
from policy_training.neural.value_learning.learner import train_dqn
from policy_training.neural.value_learning.policy import QPolicy


@dataclass(frozen=True)
class QCheckpoint:
    run: str
    width: int
    majority_action: int
    test_seed: int
    sessions_sha256: str | None
    numeric_dim: int = 6
    action_count: int = 3
    input_identity: str | None = None
    dataset_identity: str | None = None


def save_policy(path: Path, model: QPolicy, spec: QCheckpoint) -> None:
    torch.save(
        {
            "format": "marketrl-dqn-v1",
            "spec": asdict(spec),
            "parameters": model.state_dict(),
        },
        path,
    )


def load_policy(path: Path) -> tuple[QPolicy, QCheckpoint]:
    payload = torch.load(path, map_location="cpu", weights_only=True)
    if payload["format"] != "marketrl-dqn-v1":
        raise ValueError("unsupported DQN checkpoint format")
    raw = payload["spec"]
    spec = QCheckpoint(
        raw["run"],
        raw["width"],
        raw["majority_action"],
        raw["test_seed"],
        raw["sessions_sha256"],
        raw.get("numeric_dim", 6),
        raw.get("action_count", 3),
        raw.get("input_identity"),
        raw.get("dataset_identity"),
    )
    model = QPolicy(
        spec.width, numeric_dim=spec.numeric_dim, action_count=spec.action_count
    )
    model.load_state_dict(payload["parameters"], strict=True)
    return model.eval(), spec


def replay_named_policy(identifier: str) -> EvaluationResult:
    with dqn_task(identifier).checkpoint() as path:
        return replay_checkpoint(path, identifier)


def replay_checkpoint(path: Path, expected: str | None = None) -> EvaluationResult:
    torch.set_num_threads(1)
    model, spec = load_policy(path)
    if expected is not None and spec.run != expected:
        raise ValueError("packaged checkpoint belongs to a different policy")
    instance = dqn_task(spec.run)
    if (instance.numeric_dim, instance.action_count) != (
        spec.numeric_dim,
        spec.action_count,
    ):
        raise ValueError("checkpoint dimensions do not match its task")
    task = instance.experiment()
    require_input_identity(
        task.input_identity, spec.input_identity, instance.legacy_input_identity
    )
    if (
        spec.dataset_identity is not None
        and spec.dataset_identity != task.data_identity
    ):
        raise ValueError("dataset fingerprint differs from the consumed examples")
    if task.splits and spec.sessions_sha256 != task.splits.fingerprint:
        raise ValueError("dataset fingerprint differs from DQN training snapshot")
    return evaluate_decisions(
        model.select, task.test, spec.majority_action, spec.test_seed
    )


@dataclass(frozen=True)
class DqnReport:
    algorithm: str
    run: str
    seed: int
    window: int
    model: QCheckpoint
    config: DqnConfig
    splits: dict[str, JsonValue] | None
    training: TrainingSummary
    validation_seed: int
    validation: EvaluationResult
    test_seed: int
    test: EvaluationResult
    checkpoint_sha256: str
    torch_version: str


def run_dqn(
    run: str, output: Path, episodes: int, seed: int, width: int | None = None
) -> DqnReport:
    instance = dqn_task(run)
    task = instance.experiment()
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    hidden_width = instance.width if width is None else width
    discount = instance.discount
    policy = QPolicy.from_network(instance.build(hidden_width))
    training_config = DqnConfig(episodes=episodes, seed=seed, discount=discount)
    training = train_dqn(policy, task.train, training_config)
    validation_seed = seed + 10_000_000
    test_seed = seed + 20_000_000
    spec = QCheckpoint(
        run,
        hidden_width,
        training.majority_action,
        test_seed,
        task.splits.fingerprint if task.splits else None,
        instance.numeric_dim,
        instance.action_count,
        task.input_identity,
        task.data_identity,
    )
    validation = evaluate_decisions(
        policy.select, task.validation, training.majority_action, validation_seed
    )
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        path = Path(tmp) / f"{run}.pt"
        save_policy(path, policy, spec)
        test = replay_checkpoint(path)
        if test != evaluate_decisions(
            policy.select, task.test, training.majority_action, test_seed
        ):
            raise ValueError("DQN checkpoint replay differs from original policy")
        report = DqnReport(
            "dqn",
            run,
            seed,
            instance.window,
            spec,
            training_config,
            task.splits.report() if task.splits else None,
            training,
            validation_seed,
            validation,
            test_seed,
            test,
            hashlib.sha256(path.read_bytes()).hexdigest(),
            str(torch.__version__),
        )
        result = path.with_suffix(".json")
        result.write_text(
            json.dumps(asdict(report), indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        path.replace(output / path.name)
        result.replace(output / result.name)
    return report
