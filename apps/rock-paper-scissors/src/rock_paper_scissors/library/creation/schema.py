"""Project declared settings schemas into the reusable scalar form contract."""

from functools import lru_cache

from pydantic import JsonValue, TypeAdapter

from game_cli.library.creation.choice import ChoiceParameter
from game_cli.library.creation.integer import IntegerParameter
from game_cli.library.creation.models import PolicyParameter, PolicyTemplate
from game_cli.library.creation.number import NumberParameter
from game_cli.library.creation.text import TextParameter
from rock_paper_scissors.library.creation.documentation import POLICIES
from rock_paper_scissors.library.creation.identity import PolicyKind
from rock_paper_scissors.library.creation.parameter_help import PARAMETERS
from rock_paper_scissors.library.manifest_settings.union import (
    MANIFEST_SETTINGS_SCHEMAS,
)

_JSON = TypeAdapter[dict[str, JsonValue]](dict[str, JsonValue])


def _object(value: JsonValue) -> dict[str, JsonValue]:
    if not isinstance(value, dict):
        raise ValueError("expected a declared settings schema object")
    return value


def _resolve(
    field: dict[str, JsonValue], schema: dict[str, JsonValue]
) -> dict[str, JsonValue]:
    reference = field.get("$ref")
    if isinstance(reference, str):
        prefix = "#/$defs/"
        if not reference.startswith(prefix):
            raise ValueError("unsupported settings schema reference")
        return _object(_object(schema["$defs"])[reference.removeprefix(prefix)])
    variants = field.get("anyOf")
    if isinstance(variants, list):
        options = tuple(
            _object(item) for item in variants if _object(item).get("type") != "null"
        )
        if len(options) != 1:
            raise ValueError(
                "policy forms require one declared scalar type per parameter"
            )
        return _resolve(options[0], schema)
    return field


def _initial(value: JsonValue) -> str:
    if value is None:
        return ""
    if isinstance(value, (str, int, float)) and not isinstance(value, bool):
        return str(value)
    raise ValueError("unsupported construction-parameter default")


def _parameter(
    name: str, value: JsonValue, schema: dict[str, JsonValue]
) -> PolicyParameter:
    field = _object(value)
    resolved = _resolve(field, schema)
    label, help_text = PARAMETERS[name]
    common = (name, label, help_text, _initial(field.get("default")))
    choices = resolved.get("enum")
    if isinstance(choices, list) and all(isinstance(item, str) for item in choices):
        return ChoiceParameter(
            *common, tuple(item for item in choices if isinstance(item, str))
        )
    match resolved.get("type"):
        case "integer":
            return IntegerParameter(*common)
        case "number":
            return NumberParameter(*common)
        case "string":
            return TextParameter(*common)
        case _:
            raise ValueError(f"unsupported construction parameter: {name}")


@lru_cache(maxsize=1)
def templates() -> tuple[PolicyTemplate, ...]:
    result: list[PolicyTemplate] = []
    for settings in MANIFEST_SETTINGS_SCHEMAS:
        schema = _JSON.validate_python(settings.model_json_schema())
        kind = PolicyKind(str(settings.model_fields["kind"].default))
        documentation = POLICIES[kind]
        parameters = tuple(
            _parameter(name, value, schema)
            for name, value in _object(schema["properties"]).items()
            if name != "kind"
        )
        result.append(
            PolicyTemplate(
                kind.value, documentation.label, documentation.description, parameters
            )
        )
    return tuple(result)
