# Concrete applications, reusable consoles and views

The console and TUI must agree on which named policy a user selected and how to run the match. The RPS app resolves the policy library and constructs the match request. The reusable game-cli package supplies presentation, controls and session assembly. Both paths use the same game definition and engine runtime.

The application owns the manifest schema and RPS recipe registry. Later manifest sources replace whole entries with the same ID. Resolving a recipe creates independent policy instances for the players. Import preview and apply validate the same typed settings or frozen table before the app writes a user entry. Benchmark report views read existing results. The separate benchmark commands produce them.

For commands see the [CLI guide](cli.md). For catalogue precedence, import behavior, match statistics and the TUI see the [policy-library guide](policy-library.md).

To compare policies under the same rules as Watch, the round-robin command takes a match factory from the application. The reusable command owns the seat order, seeds, results and standings. RPS supplies its existing Watch factory, so TOML overrides, learner feedback and saved-table seat restrictions apply to tournaments too.

## Reusing and specializing views

`View[ModelT, ResultT]` is the shared interface. GameView, HistoryView and
StatusView preserve public matrix observations, completed transitions and typed
outcomes. Plain views return text and contain no terminal I/O or game driver.
Compose or replace them through ConsoleViews and PlainPresentationFactory.
An application can subclass a plain view or implement its matching protocol.

`TuiView[ModelT, WidgetT]` combines presentation with a declared widget
capability. TextualView adapts a text formatter to a widget; TuiGameView,
TuiHistoryView and TuiStatusView provide named base implementations. TuiViews
accepts replacements independently. The plain and widget views reuse the same
model types and formatting strategies.

For another matrix game, declare its action type/specification and labels, then
compose MatrixConsoleDefinition with a typed parser and presentation factory.
Provide a CommandConfiguration with concrete Pydantic Settings/CliApp schemas.
Concrete PlayCommand[ActionT] implementations return ConfiguredOpponent[ActionT],
including explicit feedback receivers. The
[four-action integer-enum example](../packages/game-cli/tests/test_generic_console.py)
exercises configuration, serialization, parsing, views, callbacks and rewards.
Text-table policy commands stay in the concrete app because their portable codec
currently requires text action identities.

MatrixTui runs the same application once in a worker. Prompt-owned submissions
reject stale and duplicate events, including retries for one decision. Blank
input remains a retry; channel closure is EOF. UI-thread messages carry permitted
observations and confirmed records; pending choices stay private. Display history
reconciles the final confirmed transition after feedback/recording failure.
Closing or unmounting releases blocking input and tracks actual worker completion.
Ctrl+C uses a distinct interrupted input state; the finalized engine report and
confirmed progress survive the re-raised process-control exception. Generic
`MessageSink[ActionT]` preserves the action relationship through presentation,
typed game messages and the screen before adapting to Textual's broad transport.
The integration follows Textual's documented
[thread worker](https://textual.textualize.io/guide/workers/#thread-workers) and
[headless testing](https://textual.textualize.io/guide/testing/) interfaces.

## Compatibility decisions

No reusable library imports the concrete app to emulate its former defaults.
Concrete Python API imports move explicitly:

<div align="center">

| Former API | Concrete replacement |
|---|---|
| game_cli.game.Gesture / STANDARD_GAME | rock_paper_scissors.game |
| game_engine.presets.paper_scissors_rock | rock_paper_scissors.game |
| game_cli.application.GameApplication() | rock_paper_scissors.application.GameApplication() |
| game_cli.settings.GameSettings / PlayArguments | rock_paper_scissors.settings |
| Concrete game_cli.commands.play.PlayCommand | rock_paper_scissors.commands.PlayCommand |
| game_cli.assembly.build_game / play_game with implicit game | rock_paper_scissors.assembly |
| game_cli.parsing.gesture.GestureInputParser | rock_paper_scissors.parsing |
| PlainRenderer(output) with implicit gestures | rock_paper_scissors.rendering.PlainRenderer |
| Concrete callback alias | rock_paper_scissors.callbacks.GameCallbackEvent |

</div>

The reusable GameApplication requires a definition and configuration adapter.
Shared assembly helpers take that application explicitly. Shared command/settings
classes are typed abstract extension points. `python -m game_cli` exits 2 with an
actionable migration message to `python -m rock_paper_scissors`. This intentional
Python-module change keeps the library dependency direction intact.

## Training and benchmarks

Training and measurement reuse game components but have different entry points from play. Concrete training settings and compatibility commands are owned by the [RPS policy bindings](policy-architecture.md#game-specific-training-entry-points). [Dataset bindings](datasets-architecture.md) share the RPS definition independently of the UI.

`packages/game-benchmarks` owns generic headless workloads, telemetry,
registration, diagnostics and native pyperf execution. The app's
`rock-paper-scissors-benchmark` / `matrix-benchmark` suite composes the two
generic headless workloads with concrete console and startup profiles.
`matrix-headless-benchmark` runs the generic pair independently. App-owned
`matrix-diagnose` and `matrix-profile-play` remain available. Startup probing
moves to `python -m rock_paper_scissors.benchmarks.startup_probe`.
Use a new output filename for each pyperf run; tiny smoke runs prove correctness,
not performance targets. See [the benchmark guide](../benchmarks/README.md).
