"""One driver advances a recorded episode while targets stay private until commitment."""

from itertools import pairwise
from typing import override

from dataset_support.prediction import PredictionExample
from game_pettingzoo.prediction.base import AGENT, ChoiceEnv, Infos, Observation, Step
from game_pettingzoo.prediction.contracts import ObservationProjector, OutcomeRule


class RecordedPredictionEnv[InputT, TargetT](ChoiceEnv):
    def __init__(
        self,
        examples: tuple[PredictionExample[InputT, TargetT], ...],
        projector: ObservationProjector[InputT],
        outcome: OutcomeRule[TargetT],
        start: int = 0,
        stop: int | None = None,
        vocabulary_size: int = 4096,
    ) -> None:
        end = len(examples) if stop is None else stop
        if not 0 <= start < end <= len(examples):
            raise ValueError("recorded target interval is outside the dataset")
        if any(
            a.target_at > b.decision_at
            for a, b in pairwise(examples[max(0, start - 1) : end])
        ):
            raise ValueError(
                "recorded episodes require each outcome before the next decision"
            )
        initial = projector.encode(examples[start].observation)
        super().__init__(
            len(initial["mask"]),
            "recorded_prediction_v0",
            action_count=outcome.action_count,
            numeric_dim=initial["numeric"].shape[1],
            token_count=initial["news"].shape[1],
            vocab_size=vocabulary_size,
        )
        self._examples = examples
        self._projector = projector
        self._outcome = outcome
        self._start_index, self._stop, self._index = start, end, start

    @override
    def _start(self, seed: int | None) -> Observation:
        self._index = self._start_index
        return self._projector.encode(self._examples[self._index].observation)

    @override
    def reset(
        self, seed: int | None = None, options: dict[str, object] | None = None
    ) -> tuple[dict[str, Observation], Infos]:
        observations, info = super().reset(seed, options)
        if self._index:
            info[AGENT]["previous_target"] = self._outcome.target_index(
                self._examples[self._index - 1].target
            )
        return observations, info

    @override
    def _advance(self, action: int) -> Step:
        example = self._examples[self._index]
        reward = self._outcome.reward(action, example.target)
        successor = self._projector.encode(example.successor)
        target = self._outcome.target_index(example.target)
        self._index += 1
        return self._result(
            successor,
            reward,
            target,
            example.identifier,
            terminated=self._index == self._stop,
            truncated=False,
        )

    @override
    def close(self) -> None:
        self.agents = []
