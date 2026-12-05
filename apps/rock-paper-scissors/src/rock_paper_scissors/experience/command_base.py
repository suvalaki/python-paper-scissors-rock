"""Every shell command declares its own typed resolution behavior."""

from abc import ABC, abstractmethod

from pydantic import BaseModel, ConfigDict
from pydantic_settings import SettingsError, get_subcommand

from rock_paper_scissors.experience.results import ExperienceResult
from rock_paper_scissors.experience.service import RpsExperience


class ExperienceCommand(BaseModel, ABC):
    model_config = ConfigDict(extra="forbid", frozen=True)

    @abstractmethod
    def resolve(self, service: RpsExperience) -> ExperienceResult: ...


def resolve_child(settings: BaseModel, service: RpsExperience) -> ExperienceResult:
    child: object = get_subcommand(settings, is_required=True)
    if not isinstance(child, ExperienceCommand):
        raise SettingsError("the selected command has no application handler")
    return child.resolve(service)
