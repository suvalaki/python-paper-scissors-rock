"""Behavioral checks for the neural policy progression."""

import pytest
import torch

from actor_critic_policy import ModelKind, build_model
from neural_policy_support.torch.encoders.fourier import FourierMarketProjection
from neural_policy_support.torch.encoders.market_attention import MarketAttention


@pytest.mark.parametrize("kind", list(ModelKind))
def test_actor_critic_learns_and_ignores_left_padding(kind: ModelKind) -> None:
    torch.manual_seed(77)
    model = build_model(kind, 6, 32, width=8, calendar_feature=5)
    prices = torch.randn(2, 3, 6)
    prices[..., 5] = torch.tensor([1.0, 3.0, 1.0])
    news = torch.randint(1, 32, (2, 3, 5))
    mask = torch.ones(2, 3, dtype=torch.bool)
    model.eval()
    with torch.no_grad():
        logits, values = model(prices, news, mask)
        padded = model(
            torch.cat((torch.randn(2, 2, 6), prices), dim=1),
            torch.cat((torch.randint(1, 32, (2, 2, 5)), news), dim=1),
            torch.cat((torch.zeros(2, 2, dtype=torch.bool), mask), dim=1),
        )
    torch.testing.assert_close(padded[0], logits, atol=1e-5, rtol=1e-5)
    torch.testing.assert_close(padded[1], values, atol=1e-5, rtol=1e-5)
    model.train()
    logits, values = model(prices, news, mask)
    (logits[:, 0].mean() + values.square().mean()).backward()
    for name, weight in model.named_parameters():
        assert weight.grad is not None, name
        assert weight.grad.isfinite().all(), name
        if ".embed." in name:
            assert weight.grad[0].count_nonzero() == 0
            assert weight.grad[news.unique()].count_nonzero() > 0


@pytest.mark.parametrize("kind", list(ModelKind))
def test_empty_history_and_absent_news_are_finite(kind: ModelKind) -> None:
    model = build_model(kind, 6, 16, width=8)
    logits, values = model(
        torch.zeros(1, 5, 6), torch.zeros(1, 5, 4, dtype=torch.long), torch.zeros(1, 5)
    )
    assert logits.shape == (1, 3) and values.shape == (1,)
    assert logits.isfinite().all() and values.isfinite().all()


def test_rotary_word_tower_distinguishes_token_order() -> None:
    torch.manual_seed(9)
    numeric = torch.zeros(1, 1, 6)
    news = torch.tensor([[[1, 2, 3, 4, 0]]])
    reversed_news = torch.tensor([[[4, 3, 2, 1, 0]]])
    fusion = build_model(ModelKind.NEWS_FUSION, 6, 16, width=8)
    tower = build_model(ModelKind.TWO_TOWER, 6, 16, width=8)
    torch.testing.assert_close(
        fusion(numeric, news)[0], fusion(numeric, reversed_news)[0]
    )
    assert not torch.allclose(tower(numeric, news)[0], tower(numeric, reversed_news)[0])
    torch.testing.assert_close(
        tower(numeric, news)[0], tower(numeric, news[..., :-1])[0]
    )


def test_fourier_clock_uses_calendar_gaps() -> None:
    project = FourierMarketProjection(1, 8, calendar_feature=0)
    with torch.no_grad():
        project.project.weight.zero_()
        project.project.weight[:, -8:] = torch.eye(8)
        project.project.bias.zero_()
    gaps = torch.tensor([[[1.0], [3.0], [1.0]]])
    mask = torch.ones(1, 3, dtype=torch.bool)
    lag = torch.tensor([-4.0, -1.0, 0.0])
    phase = lag[:, None] * 2 * torch.pi / (4 ** torch.arange(1.0, 5.0))
    torch.testing.assert_close(
        project(gaps, mask)[0], torch.cat((phase.sin(), phase.cos()), dim=-1)
    )


def test_market_attention_cannot_read_future_periods() -> None:
    torch.manual_seed(1)
    layer = MarketAttention(8)
    original = torch.randn(1, 5, 8)
    changed = original.clone()
    changed[:, 3:] += 9
    mask = torch.ones(1, 5, dtype=torch.bool)
    torch.testing.assert_close(
        layer(original, mask)[:, :3], layer(changed, mask)[:, :3]
    )
