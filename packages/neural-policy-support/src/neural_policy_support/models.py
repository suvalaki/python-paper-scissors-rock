"""Framework-independent neural architecture identities."""

from enum import StrEnum


class ModelKind(StrEnum):
    NUMERIC_MLP = "numeric-mlp"
    NUMERIC_TRANSFORMER = "numeric-transformer"
    NEWS_FUSION = "news-fusion"
    TWO_TOWER = "two-tower"
