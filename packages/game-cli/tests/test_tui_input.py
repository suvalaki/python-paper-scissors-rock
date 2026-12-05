"""Prompt ownership and shutdown cannot accidentally submit or strand a read."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from game_cli.tui.input import PromptInput


def test_blank_input_is_a_retry_and_duplicate_or_stale_submissions_are_rejected() -> (
    None
):
    source = PromptInput()
    first = source.begin_prompt()
    assert first is not None
    assert source.submit(first, "")
    assert not source.submit(first, "ignored")
    assert source.readline() == "\n"
    second = source.begin_prompt()
    assert second is not None and second != first
    assert not source.submit(first, "stale")
    assert source.submit(second, "north")
    assert source.readline() == "north\n"


def test_close_releases_waiting_read_and_is_idempotent() -> None:
    source = PromptInput()
    token = source.begin_prompt()
    assert token is not None
    with ThreadPoolExecutor(max_workers=1) as pool:
        blocked = pool.submit(source.readline)
        source.close()
        source.close()
        assert blocked.result(timeout=2) == ""
    assert source.begin_prompt() is None
    assert not source.submit(token, "late")
    assert source.readline() == ""


def test_interrupt_releases_read_and_cleanup_preserves_reason() -> None:
    source = PromptInput()
    token = source.begin_prompt()
    assert token is not None
    with ThreadPoolExecutor(max_workers=1) as pool:
        blocked = pool.submit(source.readline)
        source.interrupt()
        source.close()
        with pytest.raises(KeyboardInterrupt):
            blocked.result(timeout=2)
    assert source.begin_prompt() is None
    assert not source.submit(token, "late")
