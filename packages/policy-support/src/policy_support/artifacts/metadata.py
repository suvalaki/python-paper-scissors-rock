"""Validate compatibility before reading cells or allocating learner tensors."""

from collections.abc import Hashable

from game_engine.domain.identities import PlayerId
from game_engine.domain.specification import MatrixSpecification
from policy_support.artifacts.base import ActionCodec
from policy_support.artifacts.json_data import integer, mapping, number, sequence, text
from policy_support.tabular.allocation.context_only import NoTerminalRow
from policy_support.tabular.allocation.terminal_row import ReservedTerminalRow
from policy_support.tabular.limits import TableLimits
from policy_support.tabular.metadata import TableMetadata
from policy_support.tabular.objective import ContinuingDiscountedReward
from policy_support.tabular.precision import ValuePrecision
from policy_support.tabular.space import HistorySpace

METADATA_FIELDS = {
    "codec",
    "actions",
    "rewards",
    "tolerance",
    "player",
    "payoff",
    "encoder",
    "history",
    "precision",
    "rows",
    "columns",
    "terminal_rows",
    "objective",
    "discount",
}


def encode_metadata[ActionT: Hashable](
    metadata: TableMetadata[ActionT], codec: ActionCodec[ActionT]
) -> dict[str, object]:
    labels = [
        codec.encode(action) for action in metadata.specification.catalogue.actions
    ]
    if len(set(labels)) != len(labels) or not all(labels):
        raise ValueError("action labels must be nonempty and unique")
    shape = metadata.shape
    return {
        "codec": codec.identity,
        "actions": labels,
        "rewards": metadata.specification.rewards,
        "tolerance": metadata.specification.tolerance,
        "player": metadata.player.name,
        "payoff": metadata.payoff.value,
        "encoder": metadata.schema.value,
        "history": shape.history_length,
        "precision": shape.precision.name,
        "rows": shape.state_count,
        "columns": shape.choice_count,
        "terminal_rows": shape.terminal_rows,
        "objective": "continuing-discounted-reward-v1",
        "discount": metadata.objective.discount,
    }


def decode_metadata[ActionT: Hashable](
    value: object,
    specification: MatrixSpecification[ActionT],
    player: PlayerId,
    codec: ActionCodec[ActionT],
    limits: TableLimits,
) -> TableMetadata[ActionT]:
    data = mapping(
        value,
        {
            "codec",
            "actions",
            "rewards",
            "tolerance",
            "player",
            "payoff",
            "encoder",
            "history",
            "precision",
            "rows",
            "columns",
            "terminal_rows",
            "objective",
            "discount",
        },
    ).copy()
    precision = ValuePrecision.__members__.get(text(data["precision"]))
    if precision is None:
        raise ValueError("unsupported value precision")
    objective = ContinuingDiscountedReward(number(data["discount"]))
    terminal_rows = integer(data["terminal_rows"])
    if terminal_rows not in (0, 1):
        raise ValueError("unsupported terminal row layout")
    space = HistorySpace(
        len(specification.catalogue.actions),
        integer(data["history"]),
        limits,
        precision,
        ReservedTerminalRow() if terminal_rows else NoTerminalRow(),
    )
    if space.shape.payload_bytes + space.shape.entries * 8 > limits.max_bytes:
        raise ValueError("table and visit payload exceed the artifact limits")
    result = TableMetadata(specification, player, space.shape, objective)
    count = len(specification.catalogue.actions)
    # Keep integral matrix identities exact rather than coercing through float.
    data["rewards"] = tuple(
        tuple(number(cell) for cell in sequence(row, count))
        for row in sequence(data["rewards"], count)
    )
    for key in ("rows", "columns", "terminal_rows"):
        integer(data[key])
    number(data["tolerance"])
    sequence(data["actions"], count)
    if data != encode_metadata(result, codec):
        raise ValueError(
            "artifact metadata is incompatible with the requested game/player"
        )
    return result
