from dataset_support.models import DatasetArtifact
from stock_close_actions.bands import DirectionBand
from stock_close_actions.base import ChoiceMapping, DeltaClassifier, PriceSource
from stock_close_actions.builder import StockCloseActionsBuilder
from stock_close_actions.models import ClosingAction
from stock_close_actions.prices import PriceRequest
from stock_close_actions.provenance import StockProvenance


def build(
    request: PriceRequest,
    source: PriceSource,
    classifier: DeltaClassifier[DirectionBand],
    mapping: ChoiceMapping[DirectionBand, int],
) -> DatasetArtifact[
    ClosingAction[DirectionBand, int], StockProvenance[DirectionBand, int]
]:
    return StockCloseActionsBuilder(request, source, classifier, mapping).build()
