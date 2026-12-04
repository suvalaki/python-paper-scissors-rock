# Stock close actions

Proposed independent distribution `stock-close-actions`, import
`stock_close_actions`. No downloader, service selection or implementation yet.

Owns `StockCloseActionsSettings`, `StockCloseActionsBuilder[BandT, ActionT]`,
normalized daily close schemas, validation, percentage changes and typed
classification/mapping composition, with dedicated tests. Use Pydantic Settings
for instrument/exchange, date range, explicit close basis and composed source,
classifier, mapping and cache settings. Threshold recipes use percentage points.
The first implementation should consume a user-supplied immutable local price
fixture; any concrete external-service loader would be its own package.

Proposed output: `DatasetArtifact[ClosingAction[BandT, ActionT], StockProvenance]`,
retaining the source delta, category and mapped action. `DeltaClassifier[BandT]`
and `ChoiceMapping[BandT, ActionT]` are explicit generic contracts in `base.py`.
The provider has no concrete game-action import or fixed choice count.
For adjacent valid closes, `delta_pct = 100 * (close - previous) / previous`;
one three-band recipe uses rise `> deadband`, fall `< -deadband` and flat
including both boundaries. A five-band recipe adds independently declared extreme
thresholds for very low/low/same/high/very high. Other finite classifiers can be
composed without changing price loading or delta calculation. Validate complete,
nonoverlapping intervals, exact threshold endpoints and exhaustive mapping into
the declared catalogue. The initial mapping strategy is explicitly bijective.
N actions require N+1 usable preceding/current closes. This is an exogenous
one-player series, not a trading environment or a game transition dataset.

The [architecture proposal](../../../docs/datasets-architecture.md#stock-close-series)
defines timestamps/availability, trading calendars, corporate actions, strict
missing/duplicate/invalid data rules, cache versions, offline behavior and source
selection questions. Reusable across target games does not imply compatibility
with arbitrary environments: each application supplies its valid typed binding.

The corresponding `apps/rock-paper-scissors/datasets/stock-close-actions/`
specialization will own `RpsStockCloseActionsSettings` and
`RpsStockCloseActionsBuilder`, the chosen three-band recipe/defaults and mapping to
the application's concrete actions. Its independent package name can be
`rps-stock-close-actions`, import `rps_stock_close_actions`. It composes this
provider; it does not duplicate downloading, price validation, delta calculation
or caching. Another five-choice app supplies its five-band recipe and mapping.
No concrete action assignment or threshold value has been silently selected here.

Future files: `src/stock_close_actions/{__init__,base,settings,builder,prices}.py`,
focused classifier/mapping implementation modules, `py.typed`,
settings/classification/mapping/validation/cache tests and a registered
`pyproject.toml`. Loader interfaces belong in this package's `base.py` until a
second concrete consumer justifies moving them into shared support. Every new
concrete loader gets its own distribution, settings, builder and tests. Test
three/five-band exact endpoints, unknown/duplicate/missing categories and actions,
typed category/action mismatches, and cache separation when thresholds or mappings
change. Raw price/delta caches can be shared; classified action caches require
matching classifier and game-mapping identity.
