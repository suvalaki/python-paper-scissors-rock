from stock_close_actions.bands import DirectionBand, FiveBand
from stock_close_actions.base import ChoiceMapping, DeltaClassifier, PriceSource
from stock_close_actions.builder import StockCloseActionsBuilder
from stock_close_actions.prices import PriceRequest


def invalid(
    request: PriceRequest,
    source: PriceSource,
    classifier: DeltaClassifier[DirectionBand],
    mapping: ChoiceMapping[FiveBand, int],
) -> None:
    StockCloseActionsBuilder[DirectionBand, int](request, source, classifier, mapping)
