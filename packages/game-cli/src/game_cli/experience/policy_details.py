"""A text details view presents the validated configuration and artifact identity."""

from collections.abc import Hashable
from typing import override

from game_cli.experience.base import PolicyDetailsView
from game_cli.library.models import PolicyDescription


class PlainPolicyDetailsView[ActionT: Hashable](PolicyDetailsView[ActionT, str]):
    @override
    def present(self, model: PolicyDescription[ActionT], /) -> str:
        lines = [
            f"{model.label} [{model.id}]",
            f"Policy: {model.kind}",
            model.description,
            f"Source: {model.origin.label}",
            f"Availability: {model.availability.message}",
            "Seats: "
            + (", ".join(player.name.lower() for player in model.positions) or "none"),
        ]
        lines.extend(f"{item.name}: {item.value}" for item in model.configuration)
        artifact = model.artifact
        if artifact is not None:
            lines.extend(
                (
                    f"Saved lookback: {artifact.history}",
                    f"Saved table: {artifact.rows} rows x {artifact.columns} actions",
                    f"Saved player: {artifact.player.name.lower()}",
                    f"Saved algorithm: {artifact.algorithm.value}",
                    f"Saved precision: {artifact.precision.name.lower()}",
                )
            )
        return "\n".join(lines) + "\n"
