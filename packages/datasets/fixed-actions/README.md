# Fixed actions

Proposed independent distribution `fixed-actions`, import `fixed_actions`.
No provider implementation or package manifest yet.

Owns `FixedActionsSettings[ActionT]`, `FixedActionsBuilder[ActionT]`, a concrete
finite repeated-choice generator and dedicated tests. Settings use Pydantic
Settings: required domain choice, nonnegative record count and a fixed-actions
literal identity/schema version. Builder construction receives the matching
`ChoiceCatalogue[ActionT]`. A stable action codec/catalogue serialization identity
is additionally required for portable caching, not uncached in-memory generation.

The mirrored `apps/rock-paper-scissors/datasets/fixed-actions/` specialization
binds the generic action type/catalogue to the application's concrete choices.
It owns named RPS settings/builder/tests and selected defaults, and delegates
generation and caching to this reusable provider. It introduces no second
repetition algorithm or dependency from this package back to the application.

Proposed build result: `DatasetArtifact[ActionPoint[ActionT], FixedProvenance]`.
Reject an unknown choice before generating records. Preserve its actual typed
identity rather than converting to a bare integer or assuming three choices.
There is no random stream: provenance explicitly records deterministic fixed
generation; a seed is not a meaningful setting or cache-key component here.

This package supplies one side of play. It does not calculate rewards, initialize
scores, fabricate observations or advance an environment. An explicitly composed
materializer can play the sequence against another action series or policy.
General input-file action loading is a future independent loader package if
needed, rather than a second behavior hidden inside this provider.

Future files: `src/fixed_actions/{__init__,settings,builder,provider}.py`,
`py.typed`, focused settings/series/cache tests and a registered `pyproject.toml`.
Test zero/one/many records, incompatible choice identities, ordered catalogue
identity, strict counts and stable content digests.
