from dataset_support.series.partitions import SeriesSlice
from dataset_support.series.source import ActionSeries
from policy_training.actors.base import CollectionActor
from policy_training.series.actor import SeriesActor


def actor(series: ActionSeries[int]) -> CollectionActor[int]:
    return SeriesActor(series, SeriesSlice(0, 1))
