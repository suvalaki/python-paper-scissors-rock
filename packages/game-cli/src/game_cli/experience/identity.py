"""Format a declared human or policy identity without inferring its role."""

from game_cli.experience.models import ParticipantIdentity, PolicyIdentity


def identity_text(identity: ParticipantIdentity) -> str:
    if isinstance(identity, PolicyIdentity):
        return f"{identity.label} [{identity.id}; {identity.kind}]"
    return identity.label
