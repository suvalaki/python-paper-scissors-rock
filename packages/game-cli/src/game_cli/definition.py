"""Declare a matrix game and compose its typed terminal components."""

from collections.abc import Hashable
from dataclasses import dataclass

from game_cli.contracts.base import PresentationFactory
from game_cli.parsing.base import InputParser
from game_engine.domain.specification import MatrixSpecification
from game_engine.domain.state import MatrixObservation


@dataclass(frozen=True, slots=True)
class MatrixConsoleDefinition[ActionT: Hashable]:
    specification: MatrixSpecification[ActionT]
    parser: InputParser[MatrixObservation[ActionT], ActionT]
    presentation: PresentationFactory[ActionT]
