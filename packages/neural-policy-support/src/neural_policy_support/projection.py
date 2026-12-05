"""Select named dataset fields into a model's explicit feature layout without Torch."""

import json
from dataclasses import dataclass, field
from hashlib import sha256
from typing import override

from dataset_support.features import ContextObservation, FeatureSchema
from neural_policy_support.base import InputEncoder
from neural_policy_support.numeric import NumericInput
from neural_policy_support.observations import FeatureWindow
from neural_policy_support.tokenization import HashTokenizer


@dataclass(frozen=True, slots=True)
class ContextProjection(InputEncoder[ContextObservation, FeatureWindow]):
    numeric: tuple[NumericInput, ...]
    text: tuple[str, ...]
    window: int = 8
    tokenizer: HashTokenizer = field(default_factory=HashTokenizer)
    calendar_field: str | None = None

    def __post_init__(self) -> None:
        if self.window < 1 or not self.numeric:
            raise ValueError(
                "this neural input layout needs numeric channels and a positive window"
            )
        if len(set(self.names)) != len(self.names) or len(set(self.text)) != len(
            self.text
        ):
            raise ValueError("input fields must not be selected twice")
        if self.calendar_field is not None and self.calendar_field not in self.names:
            raise ValueError("calendar field must be selected as a numeric channel")

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(name for field in self.numeric for name in field.names)

    @property
    def calendar_index(self) -> int | None:
        return (
            None
            if self.calendar_field is None
            else self.names.index(self.calendar_field)
        )

    @property
    def identity(self) -> str:
        payload = [
            self.names,
            self.text,
            self.window,
            self.tokenizer.identity,
            self.calendar_field,
            [(field.names, field.specification) for field in self.numeric],
        ]
        return sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()

    def schema_identity(self, schema: FeatureSchema) -> str:
        numeric = {field.name: field for field in schema.numeric}
        text = {field.name: field for field in schema.text}
        try:
            selected = FeatureSchema(
                tuple(numeric[field.source_name] for field in self.numeric),
                tuple(text[name] for name in self.text),
                schema.version,
            )
        except KeyError as error:
            raise ValueError(
                f"dataset does not provide selected input field {error.args[0]!r}"
            ) from error
        return selected.identity

    def compatibility_identity(self, schema: FeatureSchema, objective: str) -> str:
        payload = [self.schema_identity(schema), self.identity, objective]
        return sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()

    @override
    def encode(self, observation: ContextObservation, /) -> FeatureWindow:
        columns = tuple(
            column for field in self.numeric for column in field.columns(observation)
        )
        rows = tuple(zip(*columns, strict=True))[-self.window :]
        texts = tuple(observation.text_column(name).values for name in self.text)
        news = tuple(
            self.tokenizer.encode(tuple(text for column in texts for text in column[i]))
            for i in range(len(observation.times))
        )[-self.window :]
        padding = self.window - len(rows)
        return FeatureWindow(
            ((0.0,) * len(self.names),) * padding + rows,
            ((0,) * self.tokenizer.token_count,) * padding + news,
            (False,) * padding + (True,) * len(rows),
        )
