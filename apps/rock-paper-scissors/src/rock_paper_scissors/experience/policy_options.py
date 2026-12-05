"""The separator delegates options to the registered policy's Pydantic schema."""

from pydantic import TypeAdapter
from pydantic_settings import CliApp, CliSettingsSource

from rock_paper_scissors.commands import OpponentSettings
from rock_paper_scissors.library.creation.identity import PolicyKind
from rock_paper_scissors.library.manifest_settings.union import (
    MANIFEST_SETTINGS_SCHEMAS,
)

_OPPONENT = TypeAdapter[OpponentSettings](OpponentSettings)
_SCHEMAS = {
    PolicyKind(str(schema.model_fields["kind"].default)): schema
    for schema in MANIFEST_SETTINGS_SCHEMAS
}


def parse_policy_options(kind: PolicyKind, args: list[str]) -> OpponentSettings:
    schema = _SCHEMAS[kind]
    source = CliSettingsSource(
        schema,
        cli_kebab_case="all",
        cli_enforce_required=True,
        cli_prog_name=f"rock-paper-scissors play --policy {kind.value} --",
        cli_exit_on_error=False,
        cli_hide_none_type=True,
    )
    settings = CliApp.run(
        schema, cli_args=args, cli_settings_source=source, cli_exit_on_error=False
    )
    return _OPPONENT.validate_python(settings)
