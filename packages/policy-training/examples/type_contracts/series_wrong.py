from policy_training.series.actor import SeriesActor
from policy_training.series.partitions import SeriesSlice
from policy_training.series.source import ActionSeries


def invalid(series: ActionSeries[int]) -> None:
    SeriesActor[str](series, SeriesSlice(0, 1))
