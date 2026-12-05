"""Human selection resolves IDs first, then unambiguous exact display names."""

from rock_paper_scissors.library.repository import RpsPolicyLibrary


def policy_id(library: RpsPolicyLibrary, name: str) -> str:
    if any(entry.id == name for entry in library.entries):
        return name
    matches = tuple(entry.id for entry in library.entries if entry.label == name)
    if len(matches) == 1:
        return matches[0]
    if matches:
        raise ValueError(
            f"ambiguous policy name {name!r}; use one of these IDs: {', '.join(matches)}"
        )
    raise ValueError(
        f"unknown opponent {name!r}; run policies list for available IDs and names"
    )
