"""Portable actor-critic inference checkpoints for the market experiments."""

from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

import torch

from actor_critic_policy import ModelKind, build_model
from actor_critic_policy.torch.network import ActorCritic


@dataclass(frozen=True)
class ModelSpec:
    kind: ModelKind
    numeric_dim: int
    vocab_size: int
    action_count: int = 3
    width: int = 32
    calendar_feature: int | None = None

    def build(self) -> ActorCritic:
        return build_model(
            self.kind,
            self.numeric_dim,
            self.vocab_size,
            self.action_count,
            self.width,
            self.calendar_feature,
        )


def save_checkpoint(
    path: Path, model: ActorCritic, spec: ModelSpec, metadata: dict[str, str]
) -> None:
    """Publish a complete PyTorch weights-only file by atomic replacement."""
    path.parent.mkdir(parents=True, exist_ok=True)
    parameters = {
        name: tensor.detach().cpu() for name, tensor in model.state_dict().items()
    }
    payload = {
        "format": "marketrl-actor-critic-v1",
        "model": asdict(spec) | {"kind": spec.kind.value},
        "parameters": parameters,
        "metadata": metadata,
    }
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        tmp = Path(temporary.name)
    try:
        torch.save(payload, tmp)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def load_checkpoint(path: Path) -> tuple[ActorCritic, ModelSpec, dict[str, str]]:
    payload = torch.load(path, map_location="cpu", weights_only=True)
    if payload["format"] != "marketrl-actor-critic-v1":
        raise ValueError("Unsupported marketrl checkpoint format")
    config = payload["model"]
    spec = ModelSpec(
        ModelKind(config["kind"]),
        config["numeric_dim"],
        config["vocab_size"],
        config["action_count"],
        config["width"],
        config["calendar_feature"],
    )
    model = spec.build()
    model.load_state_dict(payload["parameters"], strict=True)
    model.eval()
    metadata = payload["metadata"]
    if not isinstance(metadata, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in metadata.items()
    ):
        raise ValueError("Checkpoint metadata must contain string keys and values")
    return model, spec, dict(metadata)
