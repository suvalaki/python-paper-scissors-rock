# Development checks

## Create a GitHub Release

Push a new tag in the form `vMAJOR.MINOR.PATCH` (for example, `v0.1.0`) on the commit you want to release. The release workflow runs the Windows and Linux checks, then publishes a GitHub Release with generated notes and the wheel and source distribution for every workspace package.

## Tests and quality checks

CI runs the configured quality checks and builds the workspace packages. To run the checks locally:

```console
uv run --locked --group learning --group datasets --group market-data pre-commit run --all-files
uv lock --check
uv build --all-packages
```

For a release smoke test, install the built wheels into a clean environment outside the checkout. Launch the CLI there to check entry points and bundled policy manifests. With the TUI extra installed, play and stop a match using the keyboard and mouse, resize the terminal, then start a second match to check that input and statistics reset.

The optional learning development group installs the locked CPU integration
stack. Full hooks and CI select learning, datasets and market-data groups; integration tests are not skipped.
Baseline game distributions remain independent of these dependencies.

The Python hooks scan the configured package source and tests, including source
files not yet tracked by Git. The equivalent individual checks are:

```console
uv run --locked --group learning --group datasets --group market-data ruff format --check .
uv run --locked --group learning --group datasets --group market-data ruff check .
uv run --locked --group learning --group datasets --group market-data ty check
uv run --locked --group learning --group datasets --group market-data pytest
uv run --locked --group learning --group datasets --group market-data pre-commit run bandit --all-files
uv run --locked --group learning --group datasets --group market-data pre-commit run radon --all-files
uv run --locked --group learning --group datasets --group market-data pre-commit run complexity --all-files
```

Ruff enforces annotations alongside formatting and lint rules. The type checker
enables all rules at error severity. Radon reports complexity; Xenon enforces at
most grade B per block/module and grade A on average. Bandit scans production
source. Tests include domain invariants, player-view boundaries, isolated
standard-library-only imports, and positive/negative static typing fixtures.

[pytest-cov](https://pytest-cov.readthedocs.io/en/latest/) is a development
dependency that collects branch coverage during the same pytest invocation used
by local checks, commit hooks, and CI. Coverage includes all workspace application
and library source;
the configuration sets no percentage threshold. Every test run prints missing
lines and branches and writes ignored `coverage.xml` and `coverage.json` reports.
The verbose pytest hook keeps the report visible in the quality-check output.
CI retains separate Windows and Linux reports as workflow artifacts for 30 days.
The JSON report includes covered and missing branch counts per file.

The dependency-isolation subprocess deliberately runs with `-I -S`, without
coverage instrumentation. Static typing fixtures also run in subprocesses.
Declarations imported only in those checks can appear uncovered in the main
process report; retain that distinction when interpreting the total.

The invalid fixtures are excluded from the normal type-check scope. Pytest invokes
the locked type checker on each fixture and verifies the intended diagnostic
categories, so missing imports or unrelated failures cannot count as success.
To inspect the examples directly:

```console
uv run --locked --group learning ty check packages/game-engine/examples/type_contracts/valid.py
uv run --locked --group learning ty check packages/game-engine/examples/type_contracts/wrong_policy.py
```

The second command intentionally exits unsuccessfully. The Hadolint hook is
limited to Dockerfiles and skips when none are present. If Dockerfiles are added,
install Hadolint on PATH locally and in CI.

## Build

```console
uv build --all-packages
```

Builds write a wheel and source distribution to ignored `dist/`. The engine wheel
includes its `py.typed` marker. GitHub Actions runs checks and workspace builds on
Windows and Linux.
