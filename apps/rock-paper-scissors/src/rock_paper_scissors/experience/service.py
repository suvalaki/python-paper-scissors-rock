"""One concrete application service resolves policies and matches for either UI."""

from pathlib import Path

from game_cli.experience.instructions import PlainInstructionsView
from game_cli.experience.library import PlainPolicyDetailsView, PlainPolicyLibraryView
from game_cli.experience.match import (
    HumanPlan,
    MatrixMatch,
    ParticipantPlan,
    PolicyPlan,
    PreparedMatch,
)
from game_cli.experience.models import (
    HumanIdentity,
    Instructions,
    MatchInformation,
    ParticipantIdentity,
    PolicyIdentity,
    Welcome,
)
from game_cli.experience.welcome import PlainWelcomeView
from game_cli.interaction.configured import ConfiguredHumanActions
from game_cli.library.models import ImportPreview
from game_cli.playback.arguments import DatasetPlaybackArguments
from game_cli.reports.models import ReportSummary
from game_cli.reports.plain import PlainReportView
from game_engine.domain.identities import PlayerId
from game_engine.domain.players import PlayerPair
from game_engine.duration.base import SessionDuration
from game_engine.duration.fixed import FixedRounds
from game_engine.duration.until_exit import UntilExit
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.commands import PlayCommand
from rock_paper_scissors.definition import DEFINITION, LABELS
from rock_paper_scissors.experience.configuration import LibraryConfiguration
from rock_paper_scissors.experience.identity import (
    duration_text,
    policy_identity,
    seat_seed,
)
from rock_paper_scissors.experience.import_view import PlainImportView
from rock_paper_scissors.experience.legacy import LegacyPreparedMatch
from rock_paper_scissors.interaction import HUMAN_ACTIONS
from rock_paper_scissors.library.creation.creator import RpsPolicyCreator
from rock_paper_scissors.library.importer import RpsPolicyImporter
from rock_paper_scissors.library.repository import RpsPolicyLibrary
from rock_paper_scissors.library.schemas import RpsPolicyEntry
from rock_paper_scissors.library.selection import policy_id
from rock_paper_scissors.settings import PlayArguments
from rps_game_definition.game import STANDARD_GAME, Gesture


class RpsExperience:
    def __init__(
        self,
        configuration: LibraryConfiguration | None = None,
        application: GameApplication | None = None,
    ) -> None:
        self.configuration = configuration or LibraryConfiguration()
        self.application = application or GameApplication()
        self.library = RpsPolicyLibrary(self.configuration.resolved_files())

    @property
    def human_actions(self) -> ConfiguredHumanActions[Gesture]:
        return HUMAN_ACTIONS

    @property
    def policy_creator(self) -> RpsPolicyCreator:
        return RpsPolicyCreator(self.library)

    @property
    def import_target(self) -> Path:
        return self.configuration.user_file

    @property
    def welcome_model(self) -> Welcome:
        return Welcome(
            "Rock / Paper / Scissors",
            "Play against a policy or recorded moves, or watch a policy take your seat.",
            (
                "Quick Play | Play | Policies | New policy | Import | Watch",
                "How to Play | Benchmark Reports | Exit",
                "CLI: policies list | policies show <id> | policies create | how-to-play",
            ),
        )

    @property
    def instructions_model(self) -> Instructions:
        return Instructions(
            "How to play Rock / Paper / Scissors",
            (
                "Choose rock, paper or scissors at the same time as your opponent.",
                "Paper beats rock; scissors beat paper; rock beats scissors.",
                "Matching choices draw. A win scores +1 and a loss scores -1.",
            ),
            (
                "Enter a listed action name or number. Enter q, quit or exit to finish.",
                "Choose a fixed number of rounds or play until exit with --forever.",
                "Ctrl+C interrupts the session and retains its completed-round summary.",
                "Adaptive SARSA learns during the match; frozen tables keep their values.",
            ),
        )

    @property
    def tui_instructions_model(self) -> Instructions:
        instructions = self.instructions_model
        return Instructions(
            instructions.title,
            instructions.rules,
            (
                "Click Rock, Paper or Scissors, or press ONE shortcut: R/P/S or 1/2/3.",
                "There is no move text box. Do not type full move names.",
                "Tab/Shift+Tab moves focus; Enter or Space activates a move button.",
                "Continuous play is selected by default. Uncheck it to choose a round count.",
                "In Play or Watch, choose a dataset to face recorded moves. Playback ends at the last selected move.",
                "Watch: Space pauses/resumes; N steps one round while paused.",
                "Watch pace: type a delay or drag the slider; Left/Right and Home/End adjust it.",
                "Esc stops a match; once it finishes, Esc returns home. Ctrl+C exits.",
                "Adaptive SARSA learns during the match; frozen tables keep their values.",
            ),
        )

    def welcome(self) -> str:
        return PlainWelcomeView().present(self.welcome_model)

    def instructions(self) -> str:
        return PlainInstructionsView().present(self.instructions_model)

    def list_policies(self) -> str:
        return PlainPolicyLibraryView[Gesture]().present(self.library.entries)

    def show_policy(self, identity: str) -> str:
        return PlainPolicyDetailsView[Gesture]().present(
            self.library.describe(identity)
        )

    def reload(self) -> None:
        files = self.library.files
        user = self.configuration.user_file.resolve()
        if user.exists() and user not in files:
            files = (*files, user)
        self.library = RpsPolicyLibrary(files)

    def named_match(
        self, identity: str, duration: SessionDuration, seed: int | None = None
    ) -> PreparedMatch[Gesture]:
        identity = policy_id(self.library, identity)
        entry = self.library.entry(identity)
        opponent = self.library.prepare(identity, PlayerId.SECOND, seed)
        return self._match(
            None, PolicyPlan(opponent), policy_identity(entry), duration, seed
        )

    def random_match(
        self, pool: tuple[str, ...], duration: SessionDuration, seed: int | None = None
    ) -> PreparedMatch[Gesture]:
        entry = self.library.select_random(pool, PlayerId.SECOND, seed)
        return self.named_match(entry.id, duration, seed)

    def watch_match(
        self,
        first: str,
        second: str,
        duration: SessionDuration,
        seed: int | None = None,
    ) -> PreparedMatch[Gesture]:
        entry = self.library.entry(second)
        policy = self.library.prepare(
            second, PlayerId.SECOND, seat_seed(seed, PlayerId.SECOND)
        )
        return self._match(
            first, PolicyPlan(policy), policy_identity(entry), duration, seed
        )

    def context_match(
        self,
        policy: str,
        dataset: str | None,
        start: int,
        rounds: int,
        seed: int | None = None,
    ) -> PreparedMatch[Gesture]:
        try:
            from rock_paper_scissors.experience.context_match import (
                prepare_context_match,
            )

            return prepare_context_match(
                policy, dataset, start, rounds, seed, self.configuration.history_limit
            )
        except ModuleNotFoundError as error:
            raise ValueError(
                "Install rock-paper-scissors[learning,datasets] to watch a model with dataset context."
            ) from error

    def recorded_match(
        self,
        arguments: DatasetPlaybackArguments,
        first: str | None,
        rounds: int | None,
        seed: int | None = None,
    ) -> PreparedMatch[Gesture]:
        recording = arguments.recorded_opponent(
            STANDARD_GAME.catalogue, lambda move: move.value, rounds
        )
        name = recording.source.name
        return self._match(
            first,
            recording.opponent,
            PolicyIdentity(f"dataset:{name}", f"Dataset {name}", "dataset"),
            FixedRounds(recording.opponent.count),
            seed,
            watch_title="Policy versus dataset",
        )

    def _match(
        self,
        first: str | None,
        second: ParticipantPlan[Gesture],
        second_identity: PolicyIdentity,
        duration: SessionDuration,
        seed: int | None,
        *,
        watch_title: str = "Policy versus policy",
    ) -> PreparedMatch[Gesture]:
        first_plan: ParticipantPlan[Gesture]
        first_identity: ParticipantIdentity
        if first is None:
            first_plan = HumanPlan(DEFINITION.parser)
            first_identity = HumanIdentity()
            title = "Rock / Paper / Scissors"
        else:
            first_entry = self.library.entry(first)
            first_policy = self.library.prepare(
                first, PlayerId.FIRST, seat_seed(seed, PlayerId.FIRST)
            )
            first_plan = PolicyPlan(first_policy)
            first_identity = policy_identity(first_entry)
            title = watch_title
        return MatrixMatch(
            STANDARD_GAME,
            LABELS,
            PlayerPair(first_plan, second),
            MatchInformation(
                title,
                PlayerPair(first_identity, second_identity),
                duration_text(duration),
                seed,
            ),
            duration,
            seed,
            self.configuration.history_limit,
        )

    def direct_match(
        self, command: PlayCommand, duration: SessionDuration
    ) -> PreparedMatch[Gesture]:
        kind = command.opponent.kind
        information = MatchInformation(
            "Rock / Paper / Scissors",
            PlayerPair(
                HumanIdentity(),
                PolicyIdentity(kind, kind.replace("-", " ").title(), kind),
            ),
            duration_text(duration),
            command.seed,
        )
        return LegacyPreparedMatch(
            self.application,
            command,
            information,
            duration,
            self.configuration.history_limit,
        )

    def legacy_match(
        self, arguments: PlayArguments, duration: SessionDuration
    ) -> PreparedMatch[Gesture]:
        command = self.application.configure_request(arguments.to_command())
        return self.direct_match(command, duration)

    def quick_match(self, *, seed: int | None = None) -> PreparedMatch[Gesture]:
        return self.random_match((), UntilExit(), seed)

    def preview_manifest(
        self, source: Path, target: Path | None = None
    ) -> ImportPreview[RpsPolicyEntry]:
        return RpsPolicyImporter(self.library).preview_manifest(
            source, target or self.import_target
        )

    def preview_table(
        self, source: Path, identity: str, label: str, target: Path | None = None
    ) -> ImportPreview[RpsPolicyEntry]:
        return RpsPolicyImporter(self.library).preview_table(
            source, identity, label, target or self.import_target
        )

    def describe_import(self, preview: ImportPreview[RpsPolicyEntry]) -> str:
        return PlainImportView().present(preview)

    def apply_import(self, preview: ImportPreview[RpsPolicyEntry]) -> None:
        self.library = RpsPolicyImporter(self.library).apply(preview)

    def report(self, path: Path) -> ReportSummary:
        try:
            from game_benchmarks.reports.loader import read_report
        except ModuleNotFoundError as error:
            raise ValueError(
                "Install rock-paper-scissors[benchmarks] to view benchmark reports."
            ) from error
        return read_report(path)

    def show_report(self, path: Path) -> str:
        return PlainReportView().present(self.report(path))
