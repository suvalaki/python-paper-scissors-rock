# game-cli

Reusable console components for the engine's finite symmetric zero-sum matrix
contracts. This library supplies typed application assembly, command/settings
bases, input parsing, callbacks and game/history/status views. It contains no
rock-paper-scissors preset or concrete policy catalogue.

An application composes `MatrixConsoleDefinition[ActionT]` from its
`MatrixSpecification[ActionT]`, `InputParser[MatrixObservation[ActionT], ActionT]`
and `PresentationFactory[ActionT]`. Supply a matching
`CommandConfiguration[ActionT]` to `GameApplication`. Concrete commands derive
from `PlayCommand[ActionT]` and implement `build_opponent`, returning a
`ConfiguredOpponent[ActionT]` with explicit decision and feedback capabilities.
This keeps policy registration and codec-specific restrictions in the consuming app.

`View[ModelT, ResultT]` is the common presentation contract. GameView,
HistoryView and StatusView retain their matrix model types. Plain implementations
produce text; `ConsoleViews` and `PlainPresentationFactory` compose them.
Override a single view or inject another implementation without copying the runtime.
`CatalogueLabels` validates complete unambiguous input labels independently of
whether identities are strings or integer enums.

The optional `tui` extra provides Textual widget views, a generic TextualView
adapter, typed TuiView widget capabilities and MatrixTui. It runs the existing
application once in a worker, uses prompt-owned input tokens and posts public
presentation messages to the UI thread. Closing the screen releases blocked input;
history is bounded for display and reconciles committed progress after failures.
No UI observer performs policy updates.

See the [application guide](../../docs/application-separation.md) for concrete
entry points, specialization examples and compatibility decisions.
