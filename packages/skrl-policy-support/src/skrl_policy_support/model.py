"""Owned epsilon-greedy model; the library alone implements value updates."""

from secrets import randbits
from typing import override

import torch
from gymnasium.spaces import Discrete
from skrl.models.torch import Model, TabularMixin
from torch import Tensor, nn

from game_engine.domain.validation import require_count
from policy_support.tabular.precision import ValuePrecision
from policy_support.tabular.shape import TableShape


class TablePolicyModel(TabularMixin, Model):
    def __init__(self, shape: TableShape, epsilon: float, seed: int | None) -> None:
        Model.__init__(
            self,
            observation_space=Discrete(shape.state_count),
            action_space=Discrete(shape.choice_count),
            device="cpu",
        )
        TabularMixin.__init__(self)
        if seed is not None:
            require_count(seed, minimum=0, name="seed")
            if seed > 2**63 - 1:
                raise ValueError("seed must fit signed int64")
        self.shape, self.epsilon = shape, epsilon
        self.generator = torch.Generator(device="cpu").manual_seed(
            seed if seed is not None else randbits(63)
        )
        dtype = (
            torch.float32
            if shape.precision is ValuePrecision.FLOAT32
            else torch.float64
        )
        self.values = nn.Parameter(
            torch.zeros(
                (shape.state_count, shape.choice_count), dtype=dtype, device="cpu"
            ),
            requires_grad=False,
        )
        self.last_action: int | None = None
        self.last_state: int | None = None

    @override
    def compute(
        self, inputs: dict[str, object], role: str = ""
    ) -> tuple[Tensor, dict[str, object]]:
        observation = inputs.get("observations")
        if (
            not isinstance(observation, Tensor)
            or observation.shape != (1, 1)
            or observation.dtype not in (torch.int32, torch.int64)
            or observation.device.type != "cpu"
        ):
            raise ValueError("model requires one CPU integer observation")
        scalar: object = observation.item()
        if not isinstance(scalar, int) or not 0 <= scalar < self.shape.state_count:
            raise ValueError("model state is outside its table")
        self.last_state = scalar
        self.last_action = self._select(scalar)
        return torch.tensor([[self.last_action]], dtype=torch.int64, device="cpu"), {}

    def _select(self, state: int) -> int:
        if state == self.shape.context_states:
            return 0
        if self.epsilon == 1 or (
            self.epsilon > 0
            and torch.rand((), generator=self.generator, device="cpu").item()
            < self.epsilon
        ):
            return int(
                torch.randint(
                    self.shape.choice_count, (), generator=self.generator, device="cpu"
                ).item()
            )
        return int(torch.argmax(self.values[state]).item())
