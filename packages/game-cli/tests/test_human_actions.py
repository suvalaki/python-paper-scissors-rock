"""Declared move controls support custom catalogues and parser submissions."""

import pytest

from game_cli.interaction.configured import ConfiguredHumanActions
from game_cli.interaction.models import HumanAction
from game_engine.domain.choices import ChoiceCatalogue


def test_integer_controls_preserve_actions_and_custom_parser_tokens() -> None:
    controls = (
        HumanAction(7, "Seven", "seven-token", ("a",)),
        HumanAction(9, "Nine", "nine-token", ("b",)),
    )
    assert (
        ConfiguredHumanActions(controls).for_catalogue(ChoiceCatalogue((7, 9)))
        == controls
    )


@pytest.mark.parametrize(
    "actions",
    [
        (HumanAction(9, "Nine", "nine", ("a",)),),
        (HumanAction(7, "Seven", "seven", ("r", "R")),),
        (HumanAction(7, "Seven", "seven", ("escape",)),),
        (HumanAction(7, "Seven", "seven", ("",)),),
        (HumanAction(7, "", "seven", ("a",)),),
        (HumanAction(7, "Seven", "\n", ("a",)),),
        (HumanAction(7, "Seven", "seven\nother", ("a",)),),
    ],
)
def test_invalid_controls_are_rejected_before_a_match(
    actions: tuple[HumanAction[int], ...],
) -> None:
    with pytest.raises(ValueError):
        ConfiguredHumanActions(actions).for_catalogue(ChoiceCatalogue((7,)))
