"""Validate a draft's declared parameter names before concrete schema decoding."""

from game_cli.library.creation.models import PolicyDraft, PolicyTemplate


def parameter_values(draft: PolicyDraft, template: PolicyTemplate) -> dict[str, str]:
    if draft.template != template.id:
        raise ValueError("construction parameters belong to a different template")
    names = tuple(value.name for value in draft.parameters)
    if len(set(names)) != len(names):
        raise ValueError("construction parameters must have unique names")
    unknown = set(names) - {field.name for field in template.parameters}
    if unknown:
        raise ValueError(
            f"unknown construction parameters: {', '.join(sorted(unknown))}"
        )
    # Omitted/empty parameters use declared defaults. Required settings remain
    # missing and are rejected by the concrete policy's schema.
    return {
        value.name: value.value.strip()
        for value in draft.parameters
        if value.value.strip()
    }
