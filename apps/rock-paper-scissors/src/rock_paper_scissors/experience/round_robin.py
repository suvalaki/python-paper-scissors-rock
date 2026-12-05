"""Resolve tournament policy IDs against the same library as Watch."""

from typing import override

from game_cli.commands.round_robin import RoundRobinCommand
from game_cli.report_output import output_adapter
from game_cli.round_robin_report import RoundRobinReport
from rock_paper_scissors.experience.command_base import ExperienceCommand
from rock_paper_scissors.experience.results import TextResult
from rock_paper_scissors.experience.service import RpsExperience


class RpsRoundRobin(RoundRobinCommand, ExperienceCommand):
    """Play every pair of named policies in both seat orders and print standings."""

    @override
    def resolve(self, service: RpsExperience) -> TextResult:
        report = self.tournament(service.watch_match)
        return TextResult(output_adapter(self.format, RoundRobinReport.text)(report))
