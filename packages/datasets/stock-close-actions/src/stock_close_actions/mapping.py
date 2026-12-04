"""An exhaustive bijection preserves canonical catalogue choices."""

from collections.abc import Hashable
from dataclasses import dataclass, field
from typing import override

from game_engine.domain.choices import ChoiceCatalogue
from stock_close_actions.base import ChoiceMapping
from stock_close_actions.validation import require_identities


@dataclass(frozen=True, slots=True)
class BijectiveChoiceMapping[BandT: Hashable, ActionT: Hashable](
    ChoiceMapping[BandT, ActionT]
):
    declared_bands: tuple[BandT, ...]
    declared_catalogue: ChoiceCatalogue[ActionT]
    assignments: tuple[tuple[BandT, ActionT], ...]
    _mapped: dict[BandT, ActionT] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        require_identities(self.declared_bands, "mapping bands")
        if not isinstance(self.assignments, tuple):
            raise ValueError("mapping inputs must be immutable tuples")
        bands = tuple(band for band, _ in self.assignments)
        actions = tuple(action for _, action in self.assignments)
        if (
            bands != self.declared_bands
            or len(set(actions)) != len(actions)
            or set(actions) != set(self.declared_catalogue.actions)
        ):
            raise ValueError(
                "mapping must bijectively cover ordered bands and the complete catalogue"
            )
        canonical = {action: action for action in self.declared_catalogue.actions}
        object.__setattr__(
            self,
            "_mapped",
            {band: canonical[action] for band, action in self.assignments},
        )

    @property
    @override
    def bands(self) -> tuple[BandT, ...]:
        return self.declared_bands

    @property
    @override
    def catalogue(self) -> ChoiceCatalogue[ActionT]:
        return self.declared_catalogue

    @property
    @override
    def pairs(self) -> tuple[tuple[BandT, ActionT], ...]:
        return tuple((band, self._mapped[band]) for band in self.bands)

    @override
    def choice(self, band: BandT, /) -> ActionT:
        return self._mapped[band]
