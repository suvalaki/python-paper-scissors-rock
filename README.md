# Python starter

A runnable, typed `src/` application with uv, Pydantic Settings, a declarative CLI,
and reproducible quality checks. The canonical Python guidance is in `AGENTS.md`.

## Create your repository

Select [Use this template](https://github.com/suvalaki/python-starter/generate)
on GitHub, choose a name for your new repository, then clone it. Follow the setup
commands below and the rename instructions when choosing your package name.

## Start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git, then
open a terminal in this directory. The commands work in PowerShell and POSIX shells.

```console
uv sync --locked
uv run --locked pre-commit install
uv run --locked python-starter
uv run --locked python-starter --message.text "Hello from uv" --output.format json
uv run --locked python -m python_starter --help
```

The first run prints `Hello, Python!`; the second prints
`{"text":"Hello from uv"}`. Python 3.13 is selected by `.python-version` and uv can
download it automatically. The package requires Python >=3.13; the selected 3.13
interpreter is the tested default. No activation or separate pip step is needed.

Git hooks are local to each checkout: run `uv run --locked pre-commit install`
after cloning, including repositories created from this template. A source ZIP
does not contain Git metadata; run `git init` before installing hooks when starting
from a ZIP. Keep uv available on PATH for the installed hooks.

## Configure and extend

Settings compose the validated `Message` and `OutputSettings` models. The nested
environment variables are `STARTER_MESSAGE__TEXT` and `STARTER_OUTPUT__FORMAT`.
For example, in PowerShell:

```powershell
$env:STARTER_MESSAGE__TEXT = "Hello from the environment"
uv run --locked python-starter
Remove-Item Env:STARTER_MESSAGE__TEXT
```

Or in a POSIX shell:

```sh
STARTER_MESSAGE__TEXT="Hello from the environment" uv run --locked python-starter
```

CLI values override constructor values, then environment values and defaults.
Messages are stripped and must remain nonblank; validated messages are immutable.
The output identity is the closed choice `plain` or `json`. `.env` files are not
loaded automatically. Avoid storing secrets in source control.

`rendering/base.py` declares `Renderer[InputT, OutputT]` before its implementations.
`PlainRenderer` and `JsonRenderer` each implement `Renderer[Message, str]` in their
own modules. `assembly.py` maps validated identities to strategy constructors.
The renderer classes have no mode switches.

`render_batch` accepts any compatible renderer and preserves its output type:

```python
from python_starter.models import Message
from python_starter.rendering.batch import render_batch
from python_starter.rendering.plain import PlainRenderer

rendered: list[str] = render_batch([Message(text="hello")], PlainRenderer())
```

The tests also substitute `Renderer[Message, int]` and a structural implementation
for `int -> str`, with static `assert_type` checks. Add a renderer in a new module;
extend `OutputFormat` and the registry if it should be available at the CLI.
Use dataclasses or TypedDict for new shapes when their roles call for them; this
example needs validated models rather than additional data containers.

## Inspect a broken generic contract

`examples/type_contracts/valid.py` declares a `Renderer[Message, str]`, passes
`Message` inputs to it, and receives `list[str]`. The paired
`examples/type_contracts/invalid.py` deliberately breaks each relationship:

- `wrong_output` declares `list[int]` for results produced as `list[str]`.
- `wrong_input` passes an integer to a renderer that accepts `Message`.

From the repository root, run these type-checking demonstrations explicitly:

```console
uv run --locked ty check --output-format concise examples/type_contracts/valid.py
uv run --locked ty check --output-format concise examples/type_contracts/invalid.py
```

The valid example exits 0. The invalid example exits 1 with exactly two errors:
`invalid-assignment` for `wrong_output` and `invalid-argument-type` for
`wrong_input`. These are expected diagnostics demonstrating how the generic
relationship is enforced. They are static examples; use the ty commands above
to inspect the contract failures.

The normal `ty check` scope is `src/` and `tests/`; intentional errors under
`examples/` stay outside it. `tests/test_type_contracts.py` explicitly checks
both files using the environment's installed ty. It requires the valid file to
pass and the invalid file to emit only those two error codes, attributed to
`invalid.py`. Missing imports, a missing checker, or unrelated failures cannot
count as success. Run this regression check on its own with:

```console
uv run --locked pytest tests/test_type_contracts.py
```

The regression check also runs in the normal pytest and pre-commit gates. The
examples receive Ruff formatting and lint checks alongside the rest of the source.

## Check and build

Run the same complete gate as the installed hook and CI:

```console
uv run --locked pre-commit run --all-files
uv build
```

For source files not yet tracked by Git, run the individual commands below, or
stage the files before `pre-commit run --all-files` so filename-based hooks can see
them. The Python hooks always scan the configured project paths.

```console
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked ty check
uv run --locked pytest
uv run --locked bandit -c pyproject.toml -r src
uv run --locked radon cc src -s -a
uv run --locked xenon --max-absolute B --max-modules B --max-average A src
uv lock --check
```

Use `uv run --locked ruff format .` to apply formatting. Ruff's `ANN` rules require
annotations and reject explicit `Any`; ty enables all its rules at error severity.
ty is gradual and does not itself reject every unannotated or unknown type, so
Ruff complements it and type relationships still require deliberate design.
See [ty's typing FAQ](https://docs.astral.sh/ty/reference/typing-faq/) and
[rule configuration](https://docs.astral.sh/ty/rules/). There is no `--strict` flag.

Radon provides the report. Xenon applies a failing gate using Radon's analysis:
at most rank B (complexity 10) per block and module, and rank A (5) on average.
These modest defaults are explicit in `.pre-commit-config.yaml`; change the hook
and matching README command together if the project needs different limits.
The gate covers application source. Tests are formatted, linted, typed and run;
Bandit scans production source without disabling its assertion rule globally.
No arbitrary coverage target is imposed.

All Python hooks run through `uv run --locked` in the project environment so ty
can see installed runtime dependencies. uv must be available on Git's PATH. Local
tools share one lockfile rather than independently resolved hook environments.

Docker is optional and no Dockerfile is shipped. The Hadolint hook is scoped to
pre-commit's `dockerfile` file type and skips when there are no Dockerfiles. Before
adding a Dockerfile, install the official [Hadolint binary](https://github.com/hadolint/hadolint#install)
on PATH locally and in CI, then run `uv run --locked pre-commit run hadolint --all-files`.
Missing Hadolint fails when a Dockerfile is present. The starter does not require
a Docker daemon. The optional GitHub Actions workflow runs the Python gates and
build on Windows and Linux; remove it if you use another CI provider.

`uv build` writes a wheel and source distribution to ignored `dist/`. The wheel
includes a `py.typed` marker. The source ZIP excludes Git, environments, caches,
credentials and build outputs. No license is assumed; choose one before publishing.

## Rename for a new project

Choose a distribution name (for example `my-app`), an import name (`my_app`), and a
CLI name (`my-app`). Keep these roles distinct while changing their references.

1. Rename `src/python_starter` to `src/my_app`.
2. Replace `python_starter` with `my_app` in Python imports, tests, examples, this README,
   and the wheel `packages` and script target in `pyproject.toml`.
3. Replace `python-starter` with `my-app` in `project.name`, the script key,
   `cli_prog_name`, tests and this README. Update the description and version.
4. Optionally replace the `STARTER_` environment prefix and its tests/docs.
5. Regenerate metadata and verify the result:

```console
uv lock
uv sync --locked
uv run --locked pre-commit install
uv run --locked my-app --help
uv run --locked pre-commit run --all-files
uv build
```

Keep `AGENTS.md` and the quality configuration when reusing the starter.
Use `uv add PACKAGE` for runtime dependencies, `uv add --dev PACKAGE` for tools,
and `uv lock --upgrade` followed by checks for deliberate upgrades. Commit
`pyproject.toml` and `uv.lock` together in your new project.

## Official references

- [uv projects](https://docs.astral.sh/uv/guides/projects/)
- [Pydantic Settings and CliApp](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [pre-commit hooks](https://pre-commit.com/#new-hooks)
- [Radon API and grades](https://radon.readthedocs.io/en/latest/api.html)
- [Xenon complexity gates](https://github.com/rubik/xenon)
