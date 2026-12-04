"""Shared precise configuration fields; concrete policies own their settings type."""

from collections.abc import Hashable
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field
from pydantic_settings import SettingsConfigDict

from policy_support.settings.base import FeedbackPolicySettings
from policy_support.settings.counts import Count, reject_boolean
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.options import TablePolicyOptions
from policy_support.tabular.parameters import LearningParameters
from policy_support.tabular.precision import ValuePrecision

type Number = Annotated[float, BeforeValidator(reject_boolean)]


class TablePolicySettings[ActionT: Hashable](FeedbackPolicySettings[ActionT]):
    model_config = SettingsConfigDict(allow_inf_nan=False)
    history: Count = Field(default=1, ge=0)
    discount: Number = Field(default=0.9, ge=0, lt=1)
    learning_rate: Number = Field(default=0.1, gt=0, le=1)
    epsilon: Number = Field(default=0.1, ge=0, le=1)
    max_states: Count = Field(default=100_000, ge=1)
    max_entries: Count = Field(default=1_000_000, ge=1)
    max_bytes: Count = Field(default=64 * 1024 * 1024, ge=1)
    precision: Literal["float32", "float64"] = "float32"
    seed: Count | None = Field(default=None, ge=0, le=2**63 - 1)

    def options(self) -> TablePolicyOptions:
        return TablePolicyOptions(
            self.history,
            ContinuingDiscountedReward(self.discount),
            TableLimits(self.max_states, self.max_entries, self.max_bytes),
            {"float32": ValuePrecision.FLOAT32, "float64": ValuePrecision.FLOAT64}[
                self.precision
            ],
        )

    def parameters(self) -> LearningParameters:
        return LearningParameters(self.learning_rate, self.epsilon)
