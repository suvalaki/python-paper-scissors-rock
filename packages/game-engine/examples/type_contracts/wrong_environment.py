"""A private state is not an observation and step results retain action type."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from game_engine.contracts.environments.base import Environment
from game_engine.domain.decisions import JointAction
from game_engine.domain.identities import PlayerId

if TYPE_CHECKING:
    from game_engine.domain.transitions import Transition


@dataclass(frozen=True)
class PrivateState:
    secret: str


def misuse(
    environment: Environment[PrivateState, str, int],
    actions: JointAction[int],
    incompatible: JointAction[str],
) -> None:
    _private_view: PrivateState = environment.observe(PlayerId.FIRST)
    environment.step(incompatible)
    _wrong_transition: Transition[str, str] = environment.step(actions)
