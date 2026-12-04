from dataset_support.base import DatasetBuilder
from dataset_support.models import ActionPoint
from fixed_actions.builder import FixedActionsBuilder
from fixed_actions.provenance import FixedProvenance
from game_engine.domain.choices import ChoiceCatalogue

builder: DatasetBuilder[ActionPoint[str], FixedProvenance[str]] = FixedActionsBuilder[
    int
](ChoiceCatalogue((10, 20)), 10, 3)
