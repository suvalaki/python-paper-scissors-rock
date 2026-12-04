"""Actionable optional learner dependency failures, separate from policy faults."""


class MissingLearnerDependencyError(RuntimeError):
    pass
