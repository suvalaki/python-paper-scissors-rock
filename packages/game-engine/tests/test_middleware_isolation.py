"""Generic operation execution stays independent of callback delivery."""

import subprocess
import sys
from pathlib import Path
from textwrap import dedent


def test_noop_middleware_runs_without_callback_or_runtime_imports() -> None:
    source = Path(__file__).resolve().parents[1] / "src"
    script = dedent("""\
        import sys
        sys.path.insert(0, sys.argv[1])
        from game_engine.contracts.middleware.base import OperationMiddleware
        from game_engine.contracts.middleware.models import ApplicationScope, RuntimeStage
        from game_engine.middleware.noop import NoopMiddleware

        middleware = NoopMiddleware()
        value = object()
        committed = []
        scope = ApplicationScope()
        assert middleware.call(RuntimeStage.SESSION, scope, lambda: value) is value
        assert middleware.commit(RuntimeStage.TRANSITION, scope, lambda: value, committed.append) is value
        assert committed == [value]
        assert middleware.teardown(RuntimeStage.CLEANUP, scope, lambda: value) is value
        forbidden = ('game_engine.callbacks', 'game_engine.measurement', 'game_engine.runtime')
        assert not any(name.startswith(forbidden) for name in sys.modules)
    """)
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-c", script, str(source)],
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr.decode(errors="replace")
