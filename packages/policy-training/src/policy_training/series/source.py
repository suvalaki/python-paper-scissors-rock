"""Snapshot the actions actually consumed, using a declared stable action codec."""

import json
from collections.abc import Hashable
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Self

from dataset_support.limits import DEFAULT_LIMITS
from game_engine.contracts.history.base import HistoryReader
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.validation import require_count
from policy_support.artifacts.base import ActionCodec
from policy_training.series.base import ActionRecord


@dataclass(frozen=True, slots=True)
class SourceReference:
    name: str
    revision: str

    def __post_init__(self) -> None:
        if not self.name.strip() or not self.revision.strip():
            raise ValueError("source name and revision must be explicit")


class UnsupportedHistoricalInputError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ActionSeries[ActionT: Hashable]:
    catalogue: ChoiceCatalogue[ActionT]
    actions: tuple[ActionT, ...]
    source: SourceReference
    codec: ActionCodec[ActionT]
    digest: str = field(init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.actions, tuple) or not self.actions:
            raise ValueError(
                "training source must be a nonempty immutable action tuple"
            )
        DEFAULT_LIMITS.require(len(self.actions))
        catalogue_actions = set(self.catalogue.actions)
        if any(action not in catalogue_actions for action in self.actions):
            raise ValueError("source actions differ from the declared catalogue")
        labels = tuple(self.codec.encode(action) for action in self.catalogue.actions)
        if not self.codec.identity.strip() or len(set(labels)) != len(labels):
            raise ValueError("source codec must identify unique catalogue actions")
        payload = {
            "schema": "training-action-series-v1",
            "source": {"name": self.source.name, "revision": self.source.revision},
            "codec": self.codec.identity,
            "catalogue": labels,
            "actions": tuple(self.codec.encode(action) for action in self.actions),
        }
        encoded = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
        object.__setattr__(self, "digest", sha256(encoded).hexdigest())

    @classmethod
    def from_history(
        cls,
        history: HistoryReader[ActionRecord[ActionT]],
        catalogue: ChoiceCatalogue[ActionT],
        source: SourceReference,
        codec: ActionCodec[ActionT],
    ) -> Self:
        records = history.snapshot()
        DEFAULT_LIMITS.require(len(records))
        for ordinal, record in enumerate(records):
            if not isinstance(record, ActionRecord):
                raise UnsupportedHistoricalInputError(
                    "expected one-sided action records; offline Q/SARSA replay is unsupported"
                )
            require_count(record.ordinal, minimum=0, name="source ordinal")
            if record.ordinal != ordinal:
                raise ValueError("source action ordinals must be contiguous from zero")
        return cls(catalogue, tuple(record.action for record in records), source, codec)
