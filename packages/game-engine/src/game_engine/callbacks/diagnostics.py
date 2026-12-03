"""Observer failures retain bounded text, never exception tracebacks."""

from dataclasses import dataclass

from game_engine.domain.outcomes import Failure


@dataclass(frozen=True, slots=True)
class CallbackDiagnostics:
    failures: tuple[Failure, ...] = ()
    dropped: int = 0

    @property
    def total_failures(self) -> int:
        return len(self.failures) + self.dropped
