"""Experiment settings and optional tuning passed unchanged to native pyperf."""

from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from policy_support.settings.counts import Count
from policy_training.settings.experiments import ExperimentSettings, OpponentExperiment


class BenchmarkSettings(BaseSettings):
    model_config = SettingsConfigDict(
        extra="forbid",
        frozen=True,
        cli_kebab_case=True,
        cli_exit_on_error=False,
        cli_enforce_required=True,
    )
    experiment: ExperimentSettings = Field(default_factory=OpponentExperiment)
    segments: Count = Field(default=1, ge=1)
    output: Path
    processes: Count | None = Field(default=None, ge=1)
    values: Count | None = Field(default=None, ge=1)
    loops: Count | None = Field(default=None, ge=0)
    warmups: Count | None = Field(default=None, ge=0)


class BenchmarkJob(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    experiment: ExperimentSettings
    segments: Count = Field(ge=1)
    revision: str
    source_sha256: str

    def metadata(self) -> dict[str, str | int | float]:
        return {
            "experiment": self.experiment.model_dump_json(),
            "segments": self.segments,
            "git_revision": self.revision,
            "source_sha256": self.source_sha256,
            "configured_rounds": self.experiment.rounds,
            "history_length": self.experiment.learner.history,
        }
