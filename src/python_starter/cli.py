"""Declarative Pydantic Settings CLI, shared by both entry points."""

from pydantic import ValidationError
from pydantic_settings import CliApp, SettingsError

from python_starter.assembly import build_renderer
from python_starter.settings import Settings


class Command(Settings):
    """Render a message as plain text or JSON."""

    def cli_cmd(self) -> None:
        """Compose configured components and write their result."""
        print(build_renderer(self.output).render(self.message))


def main() -> None:
    """Run the structurally defined command with Pydantic's CLI facilities."""
    try:
        CliApp.run(Command)
    except (ValidationError, SettingsError) as error:
        raise SystemExit(str(error)) from error
