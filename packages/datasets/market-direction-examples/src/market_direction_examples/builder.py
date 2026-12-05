"""Build causal feature windows and private outcomes through engine history contracts."""

import json
from dataclasses import asdict, dataclass
from datetime import datetime, time
from decimal import Decimal
from hashlib import sha256
from itertools import pairwise
from typing import override
from zoneinfo import ZoneInfo

from dataset_support.base import DatasetBuilder
from dataset_support.features import (
    ContextObservation,
    FeatureSchema,
    NumericColumn,
    TextColumn,
)
from dataset_support.frozen_history import FrozenHistory
from dataset_support.models import DatasetArtifact, HistoryExtent
from dataset_support.prediction import PredictionExample
from market_direction_examples.base import MarketRecord, NumericTransform, TextTransform
from market_direction_examples.numeric import DEFAULT_NUMERIC, DEFAULT_TEXT
from market_direction_examples.provenance import (
    MarketExamplesProvenance,
    source_fingerprint,
)
from stock_close_actions.arithmetic import percentage_change
from stock_close_actions.bands import DirectionBand
from stock_close_actions.three_bands import ThreeBandClassifier

DEFAULT_EXCHANGE_ZONE = ZoneInfo("America/New_York")


@dataclass(frozen=True, slots=True)
class MarketExamplesBuilder[RecordT: MarketRecord](
    DatasetBuilder[
        PredictionExample[ContextObservation, DirectionBand], MarketExamplesProvenance
    ]
):
    records: tuple[RecordT, ...]
    ticker: str
    window: int = 8
    flat_threshold: Decimal = Decimal("0.5")
    exchange_zone: ZoneInfo = DEFAULT_EXCHANGE_ZONE
    session_close: time = time(16)
    numeric: tuple[NumericTransform[RecordT], ...] = DEFAULT_NUMERIC
    text: tuple[TextTransform[RecordT], ...] = DEFAULT_TEXT

    def __post_init__(self) -> None:
        if self.window < 1 or len(self.records) < 2 or not self.ticker.strip():
            raise ValueError(
                "examples need a positive window, ticker and two source records"
            )
        if any(a.date >= b.date for a, b in pairwise(self.records)):
            raise ValueError("source records must be strictly chronological")
        ThreeBandClassifier(self.flat_threshold)
        self._require_available_news()

    def _require_available_news(self) -> None:
        for index, row in enumerate(self.records):
            if any(article.available_at > self._instant(index) for article in row.news):
                raise ValueError("source news must be available by its record cutoff")

    def context_at(self, stop: int) -> ContextObservation:
        """Use only records strictly before stop; no outcome is required for inference."""
        if not 1 <= stop <= len(self.records):
            raise ValueError("context cutoff is outside source history")
        indices = range(max(0, stop - self.window), stop)
        schema = FeatureSchema(
            tuple(t.field for t in self.numeric), tuple(t.field for t in self.text)
        )
        numeric = tuple(
            self._numeric_column(transform, indices) for transform in self.numeric
        )
        text = tuple(
            TextColumn(t.field.name, tuple(t.value(self.records[i]) for i in indices))
            for t in self.text
        )
        times = tuple(self._instant(i) for i in indices)
        return ContextObservation(schema, numeric, text, times, self._instant(stop - 1))

    def _numeric_column(
        self, transform: NumericTransform[RecordT], indices: range
    ) -> NumericColumn:
        values = tuple(
            transform.value(self.records[max(0, i - 1)], self.records[i])
            for i in indices
        )
        return NumericColumn(
            transform.field.name,
            tuple(0.0 if v is None else v for v in values),
            tuple(v is not None for v in values),
        )

    def _instant(self, index: int) -> datetime:
        return datetime.combine(
            self.records[index].date, self.session_close, self.exchange_zone
        )

    def _example(
        self, index: int
    ) -> PredictionExample[ContextObservation, DirectionBand]:
        pct = percentage_change(
            Decimal(str(self.records[index - 1].close)),
            Decimal(str(self.records[index].close)),
        )
        target = ThreeBandClassifier(self.flat_threshold).classify(pct)
        return PredictionExample(
            index - 1,
            self.records[index].date.isoformat(),
            self.context_at(index),
            self.context_at(index + 1),
            target,
            self._instant(index),
            self._instant(index - 1),
        )

    @override
    def build(
        self,
    ) -> DatasetArtifact[
        PredictionExample[ContextObservation, DirectionBand], MarketExamplesProvenance
    ]:
        records = tuple(self._example(i) for i in range(1, len(self.records)))
        canonical = json.dumps(
            [asdict(record) for record in records],
            default=str,
            separators=(",", ":"),
            allow_nan=False,
        )
        provenance = MarketExamplesProvenance(
            self.ticker,
            source_fingerprint(self.records),
            records[0].observation.schema.identity,
            sha256(canonical.encode()).hexdigest(),
            self.window,
            str(self.flat_threshold),
        )
        return DatasetArtifact(
            FrozenHistory(records),
            HistoryExtent(len(records), len(records)),
            provenance,
        )
