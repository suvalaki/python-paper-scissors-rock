"""A new dataset/input configuration is data, rather than a new policy implementation."""

from dataclasses import replace
from pathlib import Path

import pytest

from actor_critic_policy import ModelKind
from actor_critic_policy.config import TrainingConfig
from dataset_support.features import FeatureSchema, NumericColumn, NumericField
from policy_training.neural.experiments import evaluate_checkpoint, run_experiment
from policy_training.neural.tasks import task_names
from rps_policy_support.dataset_bindings import dataset_configuration
from rps_policy_support.input_settings import InputSettings
from rps_ppo_policy import instances, task_catalogue


def test_new_named_input_configuration_trains_without_new_entrypoints_or_policy_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    configured = instances.PpoInstance(
        id="configured-subset",
        label="Configured fields",
        dataset="aapl-market-news",
        configuration=instances.Architecture(kind=ModelKind.NUMERIC_MLP, width=8),
        inputs=InputSettings(
            numeric_fields=("close_return", "volume_change", "elapsed_days"),
            text_fields=(),
        ),
    )
    original = instances.named_policies()
    monkeypatch.setattr(instances, "named_policies", lambda: (*original, configured))
    monkeypatch.setattr(
        task_catalogue, "named_policies", lambda: (*original, configured)
    )
    assert "configured-subset" in task_names()
    report = run_experiment(
        configured.id, tmp_path, TrainingConfig(episodes=1, seed=33)
    )
    assert report.model.numeric_dim == 3
    assert report.test == evaluate_checkpoint(
        tmp_path / f"{configured.id}.pt", configured.id
    )

    changed = configured.model_copy(
        update={
            "inputs": InputSettings(
                numeric_fields=("volume_change", "close_return", "elapsed_days"),
                text_fields=(),
            )
        }
    )
    monkeypatch.setattr(instances, "named_policies", lambda: (*original, changed))
    with pytest.raises(ValueError, match="input schema"):
        evaluate_checkpoint(tmp_path / f"{configured.id}.pt", configured.id)


def test_frozen_policy_accepts_additional_unselected_fields_from_a_compatible_dataset() -> (
    None
):
    context = (
        dataset_configuration("aapl-market-news")
        .build()
        .history.snapshot()[10]
        .observation
    )
    extended = replace(
        context,
        schema=FeatureSchema(
            (*context.schema.numeric, NumericField("interest_rate", "percent")),
            context.schema.text,
        ),
        numeric=(
            *context.numeric,
            NumericColumn(
                "interest_rate",
                (4.5,) * len(context.times),
                (True,) * len(context.times),
            ),
        ),
    )
    instance = instances.named_policy("market-mlp")
    network = instance.frozen(extended.schema)
    assert network.infer(instance.inputs.projection().encode(context)) == network.infer(
        instance.inputs.projection().encode(extended)
    )
