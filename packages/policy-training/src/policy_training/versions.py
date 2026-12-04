"""Producer identities are diagnostic for inference and strict for exact resume."""

from importlib.metadata import version

from policy_support.artifacts.models import InferenceArtifact, LearnerVersions
from skrl_policy_support.snapshots import BackendSnapshot


def current_versions() -> LearnerVersions:
    return LearnerVersions(
        *(
            version(name)
            for name in ("skrl", "torch", "skrl-policy-support", "policy-support")
        )
    )


def inference(snapshot: BackendSnapshot[str]) -> InferenceArtifact[str]:
    return InferenceArtifact(
        snapshot.table, snapshot.algorithm, snapshot.parameters, current_versions()
    )
