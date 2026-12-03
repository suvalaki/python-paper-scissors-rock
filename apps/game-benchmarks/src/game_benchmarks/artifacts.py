"""Publish benchmark evidence with the JSON as a single atomic commit point.

``profile_artifact`` points to an immutable profile with a content digest. Readers
requiring a matched pair should resolve that path relative to the JSON directory.
The familiar ``.profile.txt`` is a compatibility copy: it is restored on ordinary
publication failures, but two independent filenames cannot be transactional under
process interruption or concurrent writers. Older profiles are retained so readers
holding an earlier report still have its matching evidence.
"""

from contextlib import suppress
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from game_benchmarks.errors import BenchmarkError
from game_benchmarks.schemas import BenchmarkReport, ProfileArtifact


class BenchmarkArtifactError(BenchmarkError):
    """Evidence could not be staged or its report pointer could not be published."""


def publish_report(output: Path, report: BenchmarkReport, profile: str) -> None:
    """Stage every payload before replacing the authoritative report JSON."""
    mirror = output.with_suffix(".profile.txt")
    output.parent.mkdir(parents=True, exist_ok=True)
    relative_profile = Path(f"{output.name}.profiles") / f"{uuid4().hex}.txt"
    artifact = ProfileArtifact(
        path=relative_profile.as_posix(),
        sha256=sha256(profile.encode("utf-8")).hexdigest(),
    )
    published = report.model_copy(update={"profile_artifact": artifact})
    with TemporaryDirectory(
        prefix=f".{output.name}.", dir=output.parent, ignore_cleanup_errors=True
    ) as directory:
        stage = Path(directory)
        staged_profile, staged_mirror = stage / "profile.txt", stage / "mirror.txt"
        staged_report, previous_mirror = (
            stage / "report.json",
            stage / "previous-profile",
        )
        staged_profile.write_text(profile, encoding="utf-8", newline="\n")
        staged_mirror.write_text(profile, encoding="utf-8", newline="\n")
        staged_report.write_text(
            published.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        if mirror.exists():
            previous_mirror.write_bytes(mirror.read_bytes())
        immutable_profile = output.parent / relative_profile
        immutable_profile.parent.mkdir(parents=True, exist_ok=True)
        staged_profile.replace(immutable_profile)
        try:
            staged_mirror.replace(mirror)
            try:
                staged_report.replace(output)
            except OSError:
                _restore_mirror(mirror, previous_mirror)
                raise
        except OSError:
            with suppress(OSError):
                immutable_profile.unlink()
            raise


def _restore_mirror(mirror: Path, previous: Path) -> None:
    try:
        if previous.exists():
            previous.replace(mirror)
        else:
            mirror.unlink()
    except OSError as exc:
        raise BenchmarkArtifactError(
            "report was not published; restoring the compatibility profile failed; "
            "the previous report remains authoritative; the compatibility copy may differ"
        ) from exc
