"""Every calibrated invocation starts fresh and validates its full workload."""

from typing import NoReturn

import pytest

from game_benchmarks import observed
from game_benchmarks.errors import BenchmarkError
from game_benchmarks.headless import (
    HeadlessSession,
    ScriptedParticipant,
    build_headless,
)
from game_benchmarks.observed import observed_timings
from game_benchmarks.settings import WorkloadSettings
from game_benchmarks.telemetry import BenchmarkTelemetry
from game_benchmarks.workloads import plain
from game_benchmarks.workloads.observed import ObservedWorkload
from game_benchmarks.workloads.plain import PlainWorkload
from game_cli.callbacks.events import ConsoleStage
from game_engine.contracts.middleware.models import RuntimeStage
from game_engine.measurement.aggregates import BoundedTimings
from game_engine.measurement.samples import Operation, Timing
from rock_paper_scissors.application import GameApplication
from rock_paper_scissors.benchmarks import application, console
from rock_paper_scissors.benchmarks.console import ConsoleWorkload
from rock_paper_scissors.commands import PlayCommand


@pytest.fixture
def settings() -> WorkloadSettings:
    return WorkloadSettings(rounds=3, choices=2, sample_limit=2, history_window=1)


@pytest.mark.parametrize("implementation", [PlainWorkload, ObservedWorkload])
def test_headless_repetitions_start_with_independent_state_and_history(
    implementation: type[PlainWorkload] | type[ObservedWorkload],
    settings: WorkloadSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sessions: list[HeadlessSession] = []

    def capture(rounds: int, choices: int, seed: int) -> HeadlessSession:
        session = build_headless(rounds, choices, seed)
        sessions.append(session)
        return session

    monkeypatch.setattr(plain, "build_headless", capture)
    monkeypatch.setattr(observed, "build_headless", capture)
    workload = implementation(settings)
    workload()
    workload()

    assert len(sessions) == 2
    first, second = sessions
    assert first.plan is not second.plan
    assert first.store is not second.store
    assert (
        len(first.store.snapshot()) == len(second.store.snapshot()) == settings.rounds
    )
    assert first.store.snapshot() == second.store.snapshot()


def test_callback_repetitions_reset_counts_and_keep_bounded_samples(
    settings: WorkloadSettings,
) -> None:
    first = observed_timings(settings)
    second = observed_timings(settings)
    assert first is not second
    first_counts = {row.operation: row.count for row in first.snapshot()}
    second_counts = {row.operation: row.count for row in second.snapshot()}
    assert first_counts == second_counts
    assert first_counts[Operation.ROUND] == settings.rounds
    assert first_counts[Operation.HISTORY_READ] == 2
    assert first_counts[Operation.FEEDBACK] == 2 * (settings.rounds + 2)
    assert all(
        len(row.recent_wall_ns) <= settings.sample_limit for row in first.snapshot()
    )


@pytest.mark.parametrize("implementation", [PlainWorkload, ObservedWorkload])
def test_headless_workload_rejects_failed_play(
    implementation: type[PlainWorkload] | type[ObservedWorkload],
    settings: WorkloadSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(*args: object) -> NoReturn:
        raise RuntimeError("participant unavailable")

    monkeypatch.setattr(ScriptedParticipant, "choose", fail)
    with pytest.raises(BenchmarkError, match="did not complete"):
        implementation(settings)()


@pytest.mark.parametrize("implementation", [PlainWorkload, ObservedWorkload])
def test_headless_workload_rejects_a_shortened_session(
    implementation: type[PlainWorkload] | type[ObservedWorkload],
    settings: WorkloadSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def shortened(rounds: int, choices: int, seed: int) -> HeadlessSession:
        return build_headless(1, choices, seed)

    monkeypatch.setattr(plain, "build_headless", shortened)
    monkeypatch.setattr(observed, "build_headless", shortened)
    with pytest.raises(BenchmarkError, match=r"expected 3 rounds.*completed 1"):
        implementation(settings)()


def test_console_repetitions_have_fresh_telemetry_and_application(
    settings: WorkloadSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    configured: list[
        tuple[BenchmarkTelemetry[RuntimeStage | ConsoleStage], GameApplication]
    ] = []
    configure = application.configure_game

    def capture(
        telemetry: BenchmarkTelemetry[RuntimeStage | ConsoleStage],
        rounds: int,
        seed: int,
    ) -> tuple[GameApplication, PlayCommand]:
        result = configure(telemetry, rounds, seed)
        configured.append((telemetry, result[0]))
        return result

    monkeypatch.setattr(application, "configure_game", capture)
    workload = ConsoleWorkload(settings)
    workload()
    workload()
    assert len(configured) == 2
    assert configured[0][0] is not configured[1][0]
    assert configured[0][1] is not configured[1][1]


def test_console_workload_passes_the_entire_requested_round_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requested: list[int] = []

    def capture(rounds: int, seed: int, sample_limit: int) -> BoundedTimings:
        requested.append(rounds)
        return BoundedTimings(sample_limit)

    monkeypatch.setattr(console, "application_timings", capture)
    ConsoleWorkload(WorkloadSettings(rounds=1001))()
    assert requested == [1001]


def test_console_workload_rejects_a_shortened_session(
    settings: WorkloadSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    configure = application.configure_game

    def shortened(
        telemetry: BenchmarkTelemetry[RuntimeStage | ConsoleStage],
        rounds: int,
        seed: int,
    ) -> tuple[GameApplication, PlayCommand]:
        return configure(telemetry, 1, seed)

    monkeypatch.setattr(application, "configure_game", shortened)
    with pytest.raises(BenchmarkError, match=r"expected 3 rounds.*completed 1"):
        ConsoleWorkload(settings)()


def test_observed_workload_rejects_incomplete_callback_evidence(
    settings: WorkloadSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = BoundedTimings.record

    def omit_round(self: BoundedTimings, timing: Timing, /) -> None:
        if timing.operation is not Operation.ROUND:
            record(self, timing)

    monkeypatch.setattr(BoundedTimings, "record", omit_round)
    with pytest.raises(BenchmarkError, match=r"incomplete for round"):
        ObservedWorkload(settings)()
