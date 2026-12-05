# game-cli

Reusable console components for the engine's finite symmetric zero-sum matrix
contracts. This library supplies typed application assembly, command/settings
bases, input parsing, callbacks and game/history/status views. It contains no
rock-paper-scissors preset or concrete policy catalogue.

`playback` supplies generic finite recorded-opponent assembly using
`dataset-support.series`. The existing match runtime scores live choices and
delivers committed feedback to the private playback cursor. CLI and TUI consumers
share file, partition and offset settings; neither imports a training application.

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

`PolicyApplication` separates human Play and policy-versus-policy Watch setup and
control views. `HumanActions[ActionT]` supplies ordered typed choices, display labels,
parser submissions and shortcut keys. `ConfiguredHumanActions` validates catalogue
coverage and key conflicts; `TextOnlyHumanActions` preserves text-only callers.
The consuming app supplies its mappings. Mouse, keyboard and typed submissions all
claim the current prompt token once before going through the existing parser.

The policy shell uses an aligned bounded history table and a compact scoreboard.
Typed actions use buttons/shortcuts; text-only compositions retain their field.
Outcome charts compare whole-session shares and a constant-space exponential
average over committed rounds. Unsupported outcome classifications disable the
three-way trend while preserving valid per-seat statistics and canonical scores.

See the [application guide](../../docs/application-separation.md) for concrete
entry points, specialization examples and compatibility decisions.
