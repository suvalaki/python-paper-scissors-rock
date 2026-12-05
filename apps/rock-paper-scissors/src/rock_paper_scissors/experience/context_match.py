"""Assemble typed dataset context and recorded actions into the existing RPS runtime."""

from game_cli.experience.match import MatrixMatch, PolicyPlan
from game_cli.experience.models import MatchInformation, PolicyIdentity
from game_cli.opponent import ConfiguredOpponent
from game_cli.playback.opponent import PlaybackOpponent
from game_engine.domain.identities import PlayerId
from game_engine.domain.players import PlayerPair
from game_engine.duration.fixed import FixedRounds
from neural_policy_support.context import ContextualPolicy
from policy_support.response import best_response
from rock_paper_scissors.definition import LABELS
from rock_paper_scissors.experience.identity import duration_text
from rps_dqn_policy.instances import DqnInstance
from rps_dqn_policy.instances import named_policies as dqn_instances
from rps_game_definition.game import STANDARD_GAME, Gesture
from rps_policy_support.contextual import DatasetContext, RpsContextDecision
from rps_policy_support.dataset_bindings import dataset_configuration
from rps_ppo_policy.instances import PpoInstance
from rps_ppo_policy.instances import named_policies as ppo_instances
from stock_close_actions.bands import DirectionBand


def model_instance(identifier: str) -> PpoInstance | DqnInstance:
    for instance in (*ppo_instances(), *dqn_instances()):
        if instance.id == identifier:
            return instance
    raise ValueError(f"unknown named model {identifier!r}")


def prepare_context_match(
    identifier: str,
    dataset: str | None,
    start: int,
    rounds: int,
    seed: int | None,
    history_limit: int,
) -> MatrixMatch[Gesture]:
    instance = model_instance(identifier)
    source = dataset_configuration(instance.dataset if dataset is None else dataset)
    projection = instance.inputs.projection()
    examples = source.build(projection.window).history.snapshot()
    if not 0 <= start < len(examples):
        raise ValueError("context start must select an existing dataset example")
    selected = examples[start : start + rounds]
    contexts = tuple(example.observation for example in selected)
    projection.encode(contexts[0])
    network = instance.frozen(contexts[0].schema)
    # Forecast actions denote directions; this app binding chooses a response to that prediction.
    responses = tuple(
        best_response(
            STANDARD_GAME, tuple(int(i == predicted) for i in range(3)), PlayerId.FIRST
        )
        for predicted in range(3)
    )
    policy = ContextualPolicy(
        DatasetContext(contexts), RpsContextDecision(projection, network, responses)
    )
    opponent = PlaybackOpponent(
        STANDARD_GAME.catalogue,
        tuple(
            STANDARD_GAME.catalogue.actions[tuple(DirectionBand).index(example.target)]
            for example in selected
        ),
    )
    duration = FixedRounds(len(selected))
    return MatrixMatch(
        STANDARD_GAME,
        LABELS,
        PlayerPair(PolicyPlan(ConfiguredOpponent(policy, ())), opponent),
        MatchInformation(
            "Policy with dataset context",
            PlayerPair(
                PolicyIdentity(instance.id, instance.label, "context-model"),
                PolicyIdentity(f"dataset:{source.id}", source.id, "dataset"),
            ),
            duration_text(duration),
            seed,
        ),
        duration,
        seed,
        history_limit,
    )
