"""The actual policy path distinguishes exploratory SARSA from maximum-Q targets."""

from dataclasses import replace

from game_engine.domain.choices import ChoiceCatalogue
from game_engine.domain.identities import PlayerId
from game_engine.domain.outcomes import CompletedSession
from game_engine.domain.specification import MatrixSpecification
from policy_support.tabular.data import TableData
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.options import TablePolicyOptions
from policy_support.tabular.parameters import LearningParameters
from q_learning_policy.builder import QLearningPolicyBuilder
from sarsa_policy.builder import SarsaPolicyBuilder
from skrl_policy_support.q_learning import QLearningBackend
from skrl_policy_support.sarsa import SarsaBackend
from tabular_policy_tests.generic_game import play_spec


def test_exploratory_sarsa_and_q_learning_have_distinct_hand_calculated_targets() -> (
    None
):
    spec = MatrixSpecification(ChoiceCatalogue(("a", "b", "c")), ((0.0, 0.0, 0.0),) * 3)
    options = TablePolicyOptions(history=0, objective=ContinuingDiscountedReward(0.5))
    parameters = LearningParameters(0.25, 1)
    for builder_type, backend_type, expected in (
        (SarsaPolicyBuilder[str], SarsaBackend[str], 23.75),
        (QLearningPolicyBuilder[str], QLearningBackend[str], 26.25),
    ):
        space = options.space(spec.catalogue)
        metadata = TableMetadata(spec, PlayerId.FIRST, space.shape, options.objective)
        backend = backend_type(metadata, space, parameters, seed=1)
        snapshot = backend.snapshot()
        data = TableData(
            metadata, ((2.0, 30.0, 10.0), (0.0, 0.0, 0.0)), snapshot.table.visits
        )
        policy = builder_type(options, parameters, 1).build(spec.catalogue)
        policy.restore(replace(snapshot, table=data))
        report = play_spec(policy, spec, PlayerId.FIRST, rounds=1)
        assert isinstance(report.outcome, CompletedSession), report.diagnostics
        assert report.outcome.progress.last_record.players.first.action == "b"
        assert policy.snapshot().table.values[0][1] == expected
