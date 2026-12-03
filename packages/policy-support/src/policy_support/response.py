"""Select a deterministic response using the entire empirical distribution."""

from collections.abc import Hashable, Sequence
from fractions import Fraction

from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.validation import require_count


def best_response[ActionT: Hashable](
    specification: MatrixSpecification[ActionT],
    weights: Sequence[int],
    player: PlayerId,
) -> ActionT:
    """Unnormalised exact scores preserve ties and avoid finite-float overflow.

    All strategies provide nonnegative integer counts or age weights. The common
    denominator cancels in argmax, so no probability rounding is necessary.
    """
    if len(weights) != len(specification.catalogue.actions):
        raise ValueError("one weight is required per declared action")
    for weight in weights:
        require_count(weight, minimum=0, name="weight")
    scores = (
        sum(
            (
                Fraction(
                    specification.rewards[candidate][opponent]
                    if player is PlayerId.FIRST
                    else -specification.rewards[opponent][candidate]
                )
                * weight
                for opponent, weight in enumerate(weights)
            ),
            start=Fraction(),
        )
        for candidate in range(len(weights))
    )
    index = max(enumerate(scores), key=lambda item: item[1])[0]
    return specification.catalogue.actions[index]
