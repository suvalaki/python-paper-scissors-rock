from dataset_support.series.partitions import SeriesSlice
from dataset_support.series.source import ActionSeries
from policy_training.series.actor import SeriesActor


def invalid(series: ActionSeries[int]) -> None:
    SeriesActor[str](series, SeriesSlice(0, 1))
