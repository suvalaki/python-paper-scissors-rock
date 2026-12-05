"""Inference artifacts bind data-derived features and field ordering to their task."""


def require_input_identity(
    expected: str | None, recorded: str | None, legacy: str | None
) -> None:
    if expected is None:
        return
    actual = legacy if recorded is None else recorded
    if actual != expected:
        raise ValueError(
            "checkpoint input schema, projection or dataset transform differs from its task"
        )
