# Concrete applications, reusable consoles and views

`game-cli` remains the package name and now lives at `packages/game-cli`.
It targets the engine's finite symmetric zero-sum matrix contracts. It does not
claim a UI or policy interface for arbitrary game environments.

The console/TUI app owns play assembly and presentation. The sibling
`game-definition` project owns Gesture and STANDARD_GAME, while concrete learned
policy packages own inference settings and optional training. Launch the game
without supplying its standard matrix:

```console
uv run --locked rock-paper-scissors play --rounds 3 fixed --choice rock
uv run --locked rock-paper-scissors-tui play --rounds 3 fixed --choice rock
uv run --locked python -m rock_paper_scissors play --rounds 3 random
```

`matrix-game` remains an application-owned alias. Match transcript, seed
precedence, policy feedback registration, quit/EOF and exit codes are preserved.
The TUI has game, scrollable history and status panels. Enter a listed name or
number, use Tab to move focus, and use Quit / Close to end a match or close its
result. Ctrl+C requests interruption. `MATRIX_TUI_HISTORY_LIMIT` bounds displayed
history (default 200), independently of canonical engine history.

Install the application's `tui`, `benchmarks`, `training` or `learning` extra
for those optional capabilities. The workspace development environment includes
TUI/benchmark checks; `uv sync --locked --group learning` adds training checks.
Base gameplay imports no Textual, pyperf, training package or learning framework.
Optional command entry points explain the required extra when it is absent.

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

The reusable GameApplication requires a definition and configuration adapter.
Shared assembly helpers take that application explicitly. Shared command/settings
classes are typed abstract extension points. `python -m game_cli` exits 2 with an
actionable migration message to `python -m rock_paper_scissors`. This intentional
Python-module change keeps the library dependency direction intact.

## Training and benchmarks

Shared policy-training requires explicit actions, rewards and opponent schedules.
Its new generic commands are `policy-train` and `policy-training-benchmark`.
Concrete policy packages own training configuration and named entry points.
The Q policy supplies `rock-paper-scissors-train`, `matrix-train` and
`matrix-training-benchmark` as mixed-learner compatibility adapters outside the
game CLI. Explicit
custom action/reward settings continue to work. Existing complete checkpoint and
inference-table schemas are preserved. No collector, update kernel or policy-owned
update lifecycle was replaced.

`packages/game-benchmarks` owns generic headless workloads, telemetry,
registration, diagnostics and native pyperf execution. The app's
`rock-paper-scissors-benchmark` / `matrix-benchmark` suite composes the two
generic headless workloads with concrete console and startup profiles.
`matrix-headless-benchmark` runs the generic pair independently. App-owned
`matrix-diagnose` and `matrix-profile-play` remain available. Startup probing
moves to `python -m rock_paper_scissors.benchmarks.startup_probe`.
Use a new output filename for each pyperf run; tiny smoke runs prove correctness,
not performance targets. See [the benchmark guide](../benchmarks/README.md).

## Dataset definitions

Reusable providers/loaders remain independently packaged under
`packages/datasets/`. Mirrored application specialization projects are under
[apps/rock-paper-scissors/datasets](../apps/rock-paper-scissors/datasets/README.md).
D1-D4 implement provider settings/builders/tests, stock classifiers/mappings,
the independently selected Yahoo loader and causal training consumption.
Thresholds and action assignments remain explicit configuration. Maintained definitions and chronological partition recipes
are separate from generated data, raw snapshots and runtime caches.

The later [policy ownership refinement](policy-training-ownership.md) extracts
engine-only game-definition and policy-support projects. Inference settings and
optional training live together per learned policy under the game policies folder.
Dataset bindings import rps_game_definition directly. D1-D4 providers/consumers
are implemented; persistent caching remains later storage work.
