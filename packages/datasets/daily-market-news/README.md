# Daily market news

Use this dataset when a policy needs to see both daily OHLCV history and news available before a decision. The builder accepts two CSVs for a single ticker. Price rows use `date,open,high,low,close,volume` and news rows use `published_on,title,url`. Use ISO dates and chronological bars. A source URL identifies each announcement.

`DailyMarketNewsBuilder` takes the ticker, paths, publisher and exchange time zones, and a local exchange cutoff for news. A date-only item becomes usable once its entire publisher-local day has ended. The builder assigns it once, to the next available session whose cutoff includes it. The first session starts with empty news. Make decisions after the bar closes. Set a conservative cutoff that precedes the close on every supplied trading day.

`build()` produces a typed `DatasetArtifact[MarketSession, MarketDatasetProvenance]`. The history supports `snapshot()` and bounded `tail(n)` reads. Provenance includes both input file digests, the ticker and the timing convention. The app-owned [AAPL instance](../../../apps/rock-paper-scissors/datasets/aapl-market-news/README.md) demonstrates a packaged configuration.
