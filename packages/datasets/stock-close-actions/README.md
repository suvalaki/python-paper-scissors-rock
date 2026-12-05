# Stock close actions

Independent `stock-close-actions` / `stock_close_actions` project. Core imports
only the standard library, engine and dataset support. Optional `[settings]`
provides `StockCloseActionsSettings`; market/numerical packages stay separate.

`StockCloseActionsBuilder[BandT, ActionT]` composes a typed `PriceSource`,
`DeltaClassifier[BandT]`, `ChoiceMapping[BandT, ActionT]` and `PriceRequest`.
Its result retains `ClosingAction[BandT, ActionT]` and
`StockProvenance[BandT, ActionT]` through the engine history reader.
These are one-sided actions with no invented opponent, observation or reward.

N actions require exactly N+1 positive finite Decimal closes. Explicit session
endpoints/count, symbol/exchange/currency, close basis and aware as-of timestamp
are required. Sources supply exact immutable ordered sessions, availability and
source/calendar identities. Gaps, duplicates, wrong extents, mixed requests and
incomplete availability fail. At least one output is required; allocation limits
are checked before loading. `source_predecessors=1` distinguishes input lookback
from retained output and policy memory.

Percentage change is `(current - previous) / previous * 100`. A completely pinned
Decimal34 half-even context includes exponent/flags/trap settings; ambient Context
and DefaultContext cannot change it. Each action retains its ordinal, both closes,
percentage, typed band, canonical action and availability. Provenance preserves
the exact snapshot, classifier, complete mapping and arithmetic schema.

`ThreeBandClassifier(d)` uses down < -d, same [-d,d], up > d.
`FiveBandClassifier(d,h)` uses very-low < -h, low [-h,-d), same [-d,d],
high (d,h], very-high > h, requiring h > d >= 0. Zero deadband retains a singleton
neutral point. `OrderedThresholdClassifier[BandT]` supports other finite sets,
including one band. `BijectiveChoiceMapping` exhaustively covers ordered bands
and the complete catalogue. No assignment or threshold is inferred. Any fitted
thresholds must be frozen from training data before held-out use.

Snapshots are explicitly retrospective. An as-of cutoff and assumed publication
schedule do not certify point-in-time availability of revised/adjusted prices.
That qualification survives in provenance; output represents game actions.

The [Yahoo loader](../yahoo-finance-prices/README.md) is independently selected.
The [RPS binding](../../../apps/rock-paper-scissors/datasets/stock-close-actions/README.md)
requires explicit thresholds/mappings. No portable loader/digest, refresh strategy
or persistent history cache is implemented; storage backends belong to #52.
