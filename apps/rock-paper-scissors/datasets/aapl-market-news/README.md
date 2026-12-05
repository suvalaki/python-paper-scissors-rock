# AAPL prices and company news

Use this instance to train or evaluate a policy against Apple price history with optional company announcements. It supplies 506 daily bars and 102 dated releases, uses Apple’s California publication dates and admits news before the Nasdaq session opens. The AAPL direction task uses this instance by default.

```python
from aapl_market_news.settings import AaplMarketNewsSettings

dataset = AaplMarketNewsSettings().builder().build()
latest = dataset.history.tail(1)[0]
print(latest.date, latest.close, latest.news)
```

Pass `prices=` and `announcements=` to use alternate Apple CSVs with the same schemas. For another ticker or exchange, configure the [generic dataset builder](../../../../packages/datasets/daily-market-news/README.md). See [source data, timing and coverage](src/aapl_market_news/fixtures/README.md) and the [policy training guide](../../../../docs/train-market-rl.md).
