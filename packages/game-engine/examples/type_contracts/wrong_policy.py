"""Intentional input/output mismatches checked by pytest."""

from dataclasses import dataclass

from game_engine.contracts.policies.base import Policy


@dataclass(frozen=True)
class Observation:
    value: int


def misuse(policy: Policy[Observation, int]) -> None:
    _wrong_output: str = policy.choose(Observation(1))
    policy.choose("wrong observation")
