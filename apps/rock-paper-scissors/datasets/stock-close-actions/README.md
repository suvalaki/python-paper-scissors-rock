# Rock-paper-scissors stock-close actions

Scaffold for `rps-stock-close-actions` / `rps_stock_close_actions`, with future
`RpsStockCloseActionsSettings` and `RpsStockCloseActionsBuilder`.

The reusable pipeline is prices -> percentage changes -> typed classifier ->
typed category-to-choice mapping. The specialization binds ActionT to Gesture,
supplies an explicitly selected classifier recipe and exhaustive bijection into
STANDARD_GAME.catalogue, and preserves BandT in ClosingAction[BandT, Gesture].
A three-band classifier can expose down/same/up; the shared provider also supports
five or another valid finite category set for other choice games.

Required maintained configuration, still **unset**: source/fixture identity and
close basis/calendar/availability, threshold recipe and Decimal endpoints,
category enum, and the exhaustive category-to-Gesture assignment. Do not infer
economic meaning from action names or fill in a default threshold. The precise
three/five-band endpoint examples and validation rules live in the
[proposal](../../../../docs/datasets-architecture.md#classification-and-choice-mapping).

The future builder composes shared `DeltaClassifier[BandT]`,
`ChoiceMapping[BandT, Gesture]` and
`StockCloseActionsBuilder[BandT, Gesture]`; it copies no price loading, validation,
percentage arithmetic or caching. Raw price/delta caches may be shared; classified
action caches include the exact classifier, thresholds, ordered game catalogue and
mapping identity. Fit thresholds on training only.

Add a separately registered manifest/settings/builder/tests when implemented.
No market service, credential, threshold, mapping assignment or data download has
been selected or performed.
