"""Select a zero-based offset and round budget within a half-open source range."""

from collections.abc import Hashable, Sequence
from dataclasses import dataclass

from game_cli.playback.opponent import PlaybackOpponent
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.validation import require_count


@dataclass(frozen=True, slots=True)
class PlaybackSelection:
    start: int = 0
    count: int | None = None

    def __post_init__(self) -> None:
        require_count(self.start, minimum=0, name="playback start")
        if self.count is not None:
            require_count(self.count, minimum=1, name="playback count")

    def select[ItemT](
        self,
        rows: Sequence[ItemT],
        *,
        first: int = 0,
        stop: int | None = None,
    ) -> Sequence[ItemT]:
        require_count(first, minimum=0, name="first source index")
        end = len(rows) if stop is None else stop
        require_count(end, minimum=1, name="exclusive source limit")
        if not first < end <= len(rows):
            raise ValueError(
                "playback partition must be a nonempty interval in the dataset"
            )
        begin = first + self.start
        if begin >= end:
            raise ValueError(
                "playback start must identify an action in the selected partition"
            )
        if self.count is not None:
            end = min(end, begin + self.count)
        return rows[begin:end]

    def opponent[ActionT: Hashable](
        self,
        actions: Sequence[ActionT],
        catalogue: ChoiceCatalogue[ActionT],
        *,
        first: int = 0,
        stop: int | None = None,
    ) -> PlaybackOpponent[ActionT]:
        selected = self.select(actions, first=first, stop=stop)
        return PlaybackOpponent(catalogue, tuple(selected))
