"""Validated workload and source identity shared with every pyperf worker."""

from pydantic import BaseModel, ConfigDict

from game_benchmarks.settings import WorkloadSettings

type MetadataValue = str | int | float


class BenchmarkJob(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    workload: WorkloadSettings
    git_revision: str
    source_sha256: str

    def metadata(self) -> dict[str, MetadataValue]:
        return {
            "configured_rounds": self.workload.rounds,
            "headless_choices": self.workload.choices,
            "seed": self.workload.seed,
            "sample_limit": self.workload.sample_limit,
            "history_window": self.workload.history_window,
            "git_revision": self.git_revision,
            "source_sha256": self.source_sha256,
        }
