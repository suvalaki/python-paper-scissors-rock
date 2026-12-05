"""Build an observation encoder for the selected architecture."""

from neural_policy_support.models import ModelKind

from .encoders.base import ObservationEncoder


def _validate_dimensions(
    numeric_dim: int,
    vocab_size: int,
    width: int,
    calendar_feature: int | None,
) -> None:
    if width < 4 or width % 4:
        raise ValueError(
            "width must be a positive multiple of four for two rotary heads"
        )
    if numeric_dim < 1 or vocab_size < 2:
        raise ValueError(
            "expected numeric features and a vocabulary with padding and unknown tokens"
        )
    if calendar_feature is not None and not 0 <= calendar_feature < numeric_dim:
        raise ValueError("calendar feature must be a valid numeric channel")


def build_encoder(
    kind: ModelKind,
    numeric_dim: int,
    vocab_size: int,
    width: int = 32,
    calendar_feature: int | None = None,
) -> ObservationEncoder:
    """Build an encoder from the serializable parameters stored with its checkpoint."""
    _validate_dimensions(numeric_dim, vocab_size, width, calendar_feature)
    encoder: ObservationEncoder
    match ModelKind(kind):
        case ModelKind.NUMERIC_MLP:
            from .encoders.mlp import NumericMLP

            encoder = NumericMLP(numeric_dim, width)
        case ModelKind.NUMERIC_TRANSFORMER:
            from .encoders.numeric_transformer import NumericTransformer

            encoder = NumericTransformer(numeric_dim, width, calendar_feature)
        case ModelKind.NEWS_FUSION:
            from .encoders.news_fusion import NewsFusion

            encoder = NewsFusion(numeric_dim, vocab_size, width, calendar_feature)
        case ModelKind.TWO_TOWER:
            from .encoders.two_tower import TwoTower

            encoder = TwoTower(numeric_dim, vocab_size, width, calendar_feature)
    return encoder
