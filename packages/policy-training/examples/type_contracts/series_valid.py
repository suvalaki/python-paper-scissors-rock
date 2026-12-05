from policy_training.actors.base import CollectionActor
from policy_training.series.actor import SeriesActor
from policy_training.series.partitions import SeriesSlice
from policy_training.series.source import ActionSeries


def actor(series: ActionSeries[int]) -> CollectionActor[int]:
    return SeriesActor(series, SeriesSlice(0, 1))
