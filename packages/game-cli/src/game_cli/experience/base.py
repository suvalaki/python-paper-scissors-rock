"""View contracts declare shared models before text and widget implementations."""

from collections.abc import Hashable
from typing import Protocol

from game_cli.experience.models import (
    Instructions,
    MatchInformation,
    SessionSummary,
    Welcome,
)
from game_cli.library.models import ImportPreview, LibraryEntry, PolicyDescription
from game_cli.statistics.models import SessionStatistics, StatisticsUnavailable
from game_cli.views.base import View


class WelcomeView[ResultT](View[Welcome, ResultT], Protocol):
    pass


class InstructionsView[ResultT](View[Instructions, ResultT], Protocol):
    pass


class MatchInformationView[ResultT](View[MatchInformation, ResultT], Protocol):
    pass


class PolicyLibraryView[ActionT: Hashable, ResultT](
    View[tuple[LibraryEntry[ActionT], ...], ResultT], Protocol
):
    pass


class PolicyDetailsView[ActionT: Hashable, ResultT](
    View[PolicyDescription[ActionT], ResultT], Protocol
):
    pass


class ImportPreviewView[DefinitionT, ResultT](
    View[ImportPreview[DefinitionT], ResultT], Protocol
):
    pass


class StatisticsView[ActionT: Hashable, ResultT](
    View[SessionStatistics[ActionT] | StatisticsUnavailable, ResultT], Protocol
):
    pass


class SessionSummaryView[ActionT: Hashable, ResultT](
    View[SessionSummary[ActionT], ResultT], Protocol
):
    pass
