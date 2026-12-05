"""Parameter labels explain construction choices in the application's language."""

PARAMETERS: dict[str, tuple[str, str]] = {
    "choice": ("Fixed move", "The move played on every round."),
    "seed": (
        "Optional random seed",
        "Leave blank for the match seed. A fixed seed repeats the policy's random choices.",
    ),
    "window": (
        "Retained history rounds",
        "Maximum recent completed rounds used as evidence; older evidence is forgotten.",
    ),
    "depth": (
        "Maximum context length",
        "Longest sequence of joint moves to match. Must be smaller than the retained window.",
    ),
    "minimum_support": (
        "Minimum context examples",
        "Required observed successors before using a matching context.",
    ),
    "history": (
        "Lookback rounds",
        "Recent joint moves included in each table state. 0 ignores history; larger values grow the table exponentially. Fixed at construction.",
    ),
    "learning_rate": (
        "Learning rate",
        "How strongly each completed round changes a value: greater than 0 and at most 1.",
    ),
    "discount": (
        "Future reward discount",
        "Weight on future rewards: 0 uses immediate rewards; must be less than 1.",
    ),
    "epsilon": (
        "Exploration probability",
        "Chance of choosing a random action during adaptive play, between 0 and 1.",
    ),
    "precision": (
        "Value precision",
        "float32 uses less memory; float64 retains more numeric precision.",
    ),
    "max_states": (
        "Maximum table states",
        "Allocation guard. Preview rejects a lookback whose table exceeds this limit.",
    ),
    "max_entries": (
        "Maximum table entries",
        "Allocation guard for all state/action cells.",
    ),
    "max_bytes": (
        "Maximum table bytes",
        "Allocation guard in bytes. This is a safety limit, not a training target.",
    ),
    "path": (
        "Saved inference table",
        "Path to a compatible exported JSON table. Relative paths here start from the launch directory; the saved reference is rebased for the user file.",
    ),
}
