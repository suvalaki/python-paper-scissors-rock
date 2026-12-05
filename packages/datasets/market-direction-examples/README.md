# Market direction examples

This reusable dataset transform publishes causal observations and separately held
direction targets. It has no dependency on policies, trainers, Torch or NumPy.

`MarketExamplesBuilder` accepts typed price/news records, an explicit ticker,
history length, exchange timing and flat threshold. It returns an engine-compatible
`DatasetArtifact` of immutable `PredictionExample` records with source, schema and
consumed-example fingerprints. `context_at(stop)` builds an inference observation
without needing any future outcome. The provider does not select experiment splits.

The default named numeric fields are `open_return`, `intraday_return`,
`price_range`, `close_return`, `volume_change` and `elapsed_days`. `headlines`
contains raw text. Inject typed `NumericTransform[RecordT]` or
`TextTransform[RecordT]` strategies to provide additional fields from richer source
records, such as interest rates or filings. Numeric absence is retained in an
explicit presence mask. The schema records names and units, with no implicit
interpretation of unknown source columns.

Source records must be chronological and news must be available by its record
cutoff. Observations exclude the target session; successors reveal it only after
the outcome. Date-precision availability joins belong to `daily-market-news`.
Model tokenization and tensors belong to neural support. Reward rules belong to
the environment adapter. See [the architecture](../../../docs/deep-learning-architecture.md).
