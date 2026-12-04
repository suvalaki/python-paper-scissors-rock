# Rock-paper-scissors stock close actions

Independent `rps-stock-close-actions` / `rps_stock_close_actions` project.
`RpsStockCloseActionsSettings` requires the provider `plan`, a Decimal percentage
`deadband` and explicit `down`, `same`, `up` Gesture assignments. They must form
a bijection over the app catalogue. The named builder composes the reusable
three-band classifier, mapping and stock builder, with no copied source algorithm.

The base binding accepts an injected `PriceSource` and imports no Yahoo/pandas/
calendar package. Selecting `[yahoo]` adds the independent loader;
`rps_stock_close_actions.yahoo_settings.RpsYahooStockSettings` composes its
`source` settings and concrete `dataset` settings. No ticker, range, price basis,
threshold or assignment is chosen by default.

Output retains `ClosingAction[DirectionBand, Gesture]` and typed retrospective
provenance. Other games can compose five or another finite band set using the
same provider. Persistent caches and automatic threshold fitting remain later work.
