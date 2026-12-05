"""Plain views share models and respect participant names and matrix tolerance."""

from dataclasses import replace
from io import StringIO
from pathlib import Path
from uuid import uuid4

from game_cli.experience.import_preview import PlainImportPreviewView
from game_cli.experience.information import PlainMatchInformationView
from game_cli.experience.instructions import PlainInstructionsView
from game_cli.experience.library import PlainPolicyDetailsView
from game_cli.experience.models import (
    HumanIdentity,
    Instructions,
    MatchInformation,
    Welcome,
)
from game_cli.experience.state import MatchState
from game_cli.experience.statistics import PlainStatisticsView
from game_cli.experience.summary import PlainSessionSummaryView, round_text
from game_cli.experience.terminal import ExperiencePresentation
from game_cli.experience.welcome import PlainWelcomeView
from game_cli.game import Record
from game_cli.labels.catalogue import CatalogueLabels
from game_cli.library.models import (
    ConfigurationValue,
    ImportPreview,
    ManifestOrigin,
    PolicyDescription,
    Ready,
    SavedTableDescription,
)
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import (
    DecisionId,
    PlayerId,
    SessionContext,
    SessionId,
)
from game_engine.domain.outcomes import (
    CompletedSession,
    CompletionReason,
    RecordedProgress,
)
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules
from policy_support.tabular.parameters import Algorithm
from policy_support.tabular.precision import ValuePrecision


def test_welcome_help_identity_and_import_preview_are_shared_models(
    information: MatchInformation,
) -> None:
    assert (
        PlainWelcomeView().present(
            Welcome("Game", "Welcome", ("Quick Play", "Policies"))
        )
        == "Game\nWelcome\n\nQuick Play\nPolicies\n"
    )
    help_text = PlainInstructionsView().present(
        Instructions("How to play", ("Choose simultaneously",), ("q exits",))
    )
    assert "Choose simultaneously" in help_text and "q exits" in help_text
    intro = PlainMatchInformationView().present(information)
    assert "First bot [first; fixed] versus Second bot [second; fixed]" in intro
    assert "Seed: 17" in intro
    preview = ImportPreview(
        Path("user.toml"), (), ("new",), ("old",), ("Unavailable dependency",), "", None
    )
    text = PlainImportPreviewView[object]().present(preview)
    assert (
        "Add: new" in text
        and "Replace: old" in text
        and "Warning: Unavailable dependency" in text
    )


def test_round_results_use_the_same_tolerance_as_statistics(
    information: MatchInformation,
) -> None:
    specification = MatrixSpecification(
        ChoiceCatalogue(("a", "b")), ((0, 0.2), (-0.2, 0)), 0.5
    )
    labels = CatalogueLabels(specification.catalogue, ("Alpha", "Beta"))
    session = SessionId(uuid4())
    environment = MatrixEnvironment(ZeroSumMatrixRules(specification))
    environment.reset(SessionContext(session))
    record = environment.step(JointAction(DecisionId(session, 1), PlayerPair("a", "b")))
    assert round_text(record, information, labels).endswith("-> draw\n")
    human = replace(
        information,
        participants=PlayerPair(HumanIdentity(), information.participants.second),
    )
    assert round_text(record, human, labels).endswith("-> tie\n")
    state = MatchState(information, specification.catalogue)
    state.bind(session)
    state.accept(record)
    text = PlainStatisticsView(information, labels).present(state.snapshot())
    assert "1 draw" in text and "score 0.2" in text


def test_policy_details_show_saved_algorithm_precision_and_history() -> None:
    artifact = SavedTableDescription(
        ("a", "b", "c"),
        PlayerId.SECOND,
        2,
        92,
        3,
        ValuePrecision.FLOAT32,
        Algorithm.SARSA,
    )
    description = PolicyDescription(
        "trained",
        "My frozen policy",
        "Saved inference",
        "frozen-sarsa",
        ManifestOrigin("User"),
        (ConfigurationValue("path", "table.json"),),
        Ready(),
        (PlayerId.SECOND,),
        artifact,
    )
    text = PlainPolicyDetailsView[str]().present(description)
    assert "Saved lookback: 2" in text
    assert "Saved table: 92 rows x 3 actions" in text
    assert "Saved algorithm: sarsa" in text
    assert "Saved precision: float32" in text


def test_summary_includes_bounded_recent_history_and_all_round_statistics(
    information: MatchInformation,
    specification: MatrixSpecification[str],
    labels: CatalogueLabels[str],
    records: tuple[Record[str], ...],
) -> None:
    state = MatchState(information, specification.catalogue, 2)
    state.bind(records[0].decision.session)
    for record in records:
        state.accept(record)
    outcome = CompletedSession(
        records[0].decision.session,
        RecordedProgress(5, records[-1]),
        CompletionReason.ROUND_BUDGET_REACHED,
    )
    text = PlainSessionSummaryView(labels).present(state.finish(outcome))
    assert "Statistics: 5 completed rounds" in text
    assert "Recent history (2 rounds)" in text
    assert "First bot: 3 wins, 1 loss, 1 draw; win rate 60.0%" in text
    assert "Round 1:" not in text
    assert "Round 4:" in text and "Round 5:" in text


def test_text_presentation_suppresses_old_and_foreign_round_messages(
    information: MatchInformation,
    specification: MatrixSpecification[str],
    labels: CatalogueLabels[str],
    records: tuple[Record[str], ...],
) -> None:
    state = MatchState(information, specification.catalogue)
    state.bind(records[0].decision.session)
    output = StringIO()
    presentation = ExperiencePresentation(output, labels, state)
    presentation.render(records[0])
    presentation.render(records[0])
    foreign = replace(
        records[1], decision=replace(records[1].decision, session=SessionId(uuid4()))
    )
    presentation.render(foreign)
    assert output.getvalue().count("Round 1:") == 1
    assert "Round 2:" not in output.getvalue()
