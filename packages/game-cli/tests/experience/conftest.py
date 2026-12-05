"""Real committed matrix records exercise shared presentation projections."""

from uuid import uuid4

import pytest

from game_cli.experience.models import MatchInformation, PolicyIdentity
from game_cli.game import Record
from game_cli.labels.catalogue import CatalogueLabels
from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import DecisionId, SessionContext, SessionId
from game_engine.domain.players import PlayerPair
from game_engine.domain.specification import MatrixSpecification
from game_engine.environments.matrix import MatrixEnvironment
from game_engine.rules.zero_sum_matrix import ZeroSumMatrixRules


@pytest.fixture
def specification() -> MatrixSpecification[str]:
    return MatrixSpecification(
        ChoiceCatalogue(("a", "b", "c", "d")),
        tuple(tuple(float(i - j) for j in range(4)) for i in range(4)),
    )


@pytest.fixture
def labels(specification: MatrixSpecification[str]) -> CatalogueLabels[str]:
    return CatalogueLabels(specification.catalogue, ("Alpha", "Beta", "Gamma", "Delta"))


@pytest.fixture
def information() -> MatchInformation:
    return MatchInformation(
        "Four-choice duel",
        PlayerPair(
            PolicyIdentity("first", "First bot", "fixed"),
            PolicyIdentity("second", "Second bot", "fixed"),
        ),
        "Five rounds",
        17,
    )


@pytest.fixture
def records(specification: MatrixSpecification[str]) -> tuple[Record[str], ...]:
    session = SessionId(uuid4())
    environment = MatrixEnvironment(ZeroSumMatrixRules(specification))
    environment.reset(SessionContext(session))
    actions = (("d", "a"), ("b", "b"), ("a", "d"), ("d", "a"), ("d", "a"))
    return tuple(
        environment.step(
            JointAction(DecisionId(session, number), PlayerPair(first, second))
        )
        for number, (first, second) in enumerate(actions, 1)
    )
