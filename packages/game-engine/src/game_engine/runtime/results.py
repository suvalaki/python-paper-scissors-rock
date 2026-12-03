"""Operational diagnostics stay separate from the original session outcome."""

from dataclasses import dataclass, field

from game_engine.callbacks.diagnostics import CallbackDiagnostics
from game_engine.domain.outcomes import Failure, SessionOutcome
from game_engine.domain.transitions import Transition

type RuntimeEvent[ObservationT, ActionT] = (
    Transition[ObservationT, ActionT]
    | SessionOutcome[Transition[ObservationT, ActionT]]
)


@dataclass(frozen=True, slots=True)
class RunReport[RecordT]:
    """Finalization failures never erase or replay committed progress."""

    outcome: SessionOutcome[RecordT]
    diagnostics: tuple[Failure, ...] = ()
    callback_diagnostics: CallbackDiagnostics = field(
        default_factory=CallbackDiagnostics
    )
