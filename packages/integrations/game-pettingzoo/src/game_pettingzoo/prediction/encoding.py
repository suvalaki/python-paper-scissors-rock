"""Array conversion is an integration boundary, separate from dataset transformation."""

from dataclasses import dataclass
from typing import override

import numpy as np

from game_pettingzoo.prediction.base import Observation
from game_pettingzoo.prediction.contracts import ObservationProjector
from neural_policy_support.base import InputEncoder
from neural_policy_support.observations import FeatureWindow


@dataclass(frozen=True, slots=True)
class ArrayProjection[InputT](ObservationProjector[InputT]):
    encoder: InputEncoder[InputT, FeatureWindow]

    @override
    def encode(self, observation: InputT, /) -> Observation:
        features = self.encoder.encode(observation)
        return {
            "numeric": np.array(features.numeric, dtype=np.float32),
            "news": np.array(features.news, dtype=np.int64),
            "mask": np.array(features.mask, dtype=np.int8),
        }
