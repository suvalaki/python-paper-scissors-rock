from dataset_support.base import DatasetBuilder
from dataset_support.models import ActionPoint, DatasetArtifact
from fixed_actions.builder import FixedActionsBuilder
from fixed_actions.provenance import FixedProvenance
from game_engine.domain.choices import ChoiceCatalogue

builder: DatasetBuilder[ActionPoint[str], FixedProvenance[str]] = FixedActionsBuilder(
    ChoiceCatalogue(("left", "right")), "left", 3
)
artifact: DatasetArtifact[ActionPoint[str], FixedProvenance[str]] = builder.build()
action: str = artifact.history.snapshot()[0].action
