"""Convert measured records to explicit report shapes and fingerprint source."""

# Read-only revision metadata uses a resolved executable and constant arguments.
import subprocess  # nosec B404
from hashlib import sha256
from pathlib import Path
from shutil import which

from game_benchmarks.errors import (
    BenchmarkDataError,
    BenchmarkProcessError,
    ProcessOperation,
)
from game_benchmarks.schemas import OperationReport
from game_engine.measurement.aggregates import BoundedTimings


def git_revision(root: Path) -> str:
    executable = which("git")
    if executable is None:
        raise BenchmarkProcessError("Git is required for benchmark revision metadata")
    try:
        result = subprocess.check_output(  # nosec B603
            [executable, "rev-parse", "HEAD"],
            cwd=root,
            stderr=subprocess.PIPE,
            timeout=10,
        )
    except subprocess.TimeoutExpired as exc:
        raise BenchmarkProcessError.timeout(ProcessOperation.GIT, exc) from exc
    except subprocess.CalledProcessError as exc:
        raise BenchmarkProcessError.failed(ProcessOperation.GIT, exc) from exc
    except OSError as exc:
        raise BenchmarkProcessError(
            f"Git revision metadata could not start: {exc}"
        ) from exc
    try:
        return result.decode("ascii").strip()
    except UnicodeDecodeError as exc:
        raise BenchmarkDataError(
            "Git revision metadata returned invalid text encoding"
        ) from exc


def operation_reports(timings: BoundedTimings) -> list[OperationReport]:
    return [
        OperationReport(
            operation=item.operation,
            count=item.count,
            retained_samples=len(item.recent_wall_ns),
            total_wall_ns=item.total_wall_ns,
            total_cpu_ns=item.total_cpu_ns,
            median_recent_ns=item.quantile_ns(0.5),
            p99_recent_ns=item.quantile_ns(0.99),
            min_ns=item.min_wall_ns,
            max_ns=item.max_wall_ns,
        )
        for item in timings.snapshot()
    ]


def source_fingerprint(root: Path) -> str:
    digest = sha256()
    paths = [root / "pyproject.toml", root / "uv.lock"]
    for directory in ("packages", "apps"):
        paths.extend((root / directory).rglob("*.py"))
        paths.extend((root / directory).rglob("pyproject.toml"))
    for path in sorted(paths):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()
