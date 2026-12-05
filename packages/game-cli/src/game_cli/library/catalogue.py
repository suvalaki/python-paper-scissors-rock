"""Resolve named and once-per-session random selections without shared learners."""

from collections.abc import Hashable
from random import Random

from game_cli.library.models import LibraryEntry, PolicyDescription, Ready
from game_cli.opponent import ConfiguredOpponent
from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification


class ResolvedPolicyLibrary[ActionT: Hashable]:
    def __init__(
        self,
        specification: MatrixSpecification[ActionT],
        entries: tuple[LibraryEntry[ActionT], ...],
    ) -> None:
        self.specification, self.entries = specification, entries
        self._entries = {entry.id: entry for entry in entries}
        if len(self._entries) != len(entries):
            raise ValueError("resolved policy IDs must be unique")

    def entry(self, identity: str) -> LibraryEntry[ActionT]:
        try:
            return self._entries[identity]
        except KeyError as error:
            raise ValueError(f"unknown policy ID: {identity}") from error

    def describe(self, identity: str) -> PolicyDescription[ActionT]:
        entry = self.entry(identity)
        inspection = entry.recipe.inspect(self.specification)
        return PolicyDescription(
            entry.id,
            entry.label,
            entry.description,
            entry.kind,
            entry.origin,
            entry.recipe.configuration_values(),
            inspection.availability,
            inspection.positions,
            inspection.artifact,
        )

    def prepare(
        self, identity: str, player: PlayerId, seed: int | None = None
    ) -> ConfiguredOpponent[ActionT]:
        return self.entry(identity).recipe.prepare(self.specification, player, seed)

    def select_random(
        self,
        pool: tuple[str, ...] = (),
        player: PlayerId = PlayerId.SECOND,
        seed: int | None = None,
    ) -> LibraryEntry[ActionT]:
        if len(set(pool)) != len(pool):
            raise ValueError("random policy pool must contain unique IDs")
        eligible = (
            self._requested_pool(pool, player) if pool else self._available_pool(player)
        )
        if not eligible:
            raise ValueError(
                "no available policies are compatible with the requested seat"
            )
        # Policy selection is reproducible simulation, not a security decision.
        return Random(seed).choice(eligible)  # nosec B311

    def _requested_pool(
        self, pool: tuple[str, ...], player: PlayerId
    ) -> tuple[LibraryEntry[ActionT], ...]:
        entries = tuple(self.entry(identity) for identity in pool)
        for entry in entries:
            description = self.describe(entry.id)
            if not isinstance(description.availability, Ready):
                raise ValueError(f"{entry.id}: {description.availability.message}")
            if player not in description.positions:
                raise ValueError(
                    f"{entry.id}: incompatible with the {player.name.lower()} seat"
                )
        return entries

    def _available_pool(self, player: PlayerId) -> tuple[LibraryEntry[ActionT], ...]:
        return tuple(entry for entry in self.entries if self._eligible(entry, player))

    def _eligible(self, entry: LibraryEntry[ActionT], player: PlayerId) -> bool:
        description = self.describe(entry.id)
        return (
            isinstance(description.availability, Ready)
            and player in description.positions
        )
