"""Raw prices and complete classifier/mapping identity qualify reproducibility."""

from collections.abc import Hashable
from dataclasses import dataclass
from typing import ClassVar, Literal

from game_engine.domain.choices import ChoiceCatalogue
from stock_close_actions.bands import ClassifierIdentity
from stock_close_actions.prices import PriceSnapshot


@dataclass(frozen=True, slots=True)
class StockProvenance[BandT: Hashable, ActionT: Hashable]:
    source: PriceSnapshot
    classifier: ClassifierIdentity[BandT]
    catalogue: ChoiceCatalogue[ActionT]
    mapping: tuple[tuple[BandT, ActionT], ...]
    arithmetic: Literal["decimal34-half-even-v1"] = "decimal34-half-even-v1"
    schema: ClassVar[Literal["stock-close-actions-v1"]] = "stock-close-actions-v1"
