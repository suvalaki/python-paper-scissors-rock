# Python development guidelines

## Design principles

- Express behavioral variation through declared types, named classes, schemas, and composed parts.
- Derive behavior from the declared structure of components.
- Represent different behaviors as distinct implementations or strategies rather than boolean switches or mode strings that send one class down different branches.
- Represent meaningful states, including validity, structurally through types.
- Use `Literal` or enums for domain identities and closed sets of choices instead of unrestricted strings.
- Give variants explicit, meaningful names.

## Structured data

- Give data passed between components a well-defined shape.
- Use dataclasses, `TypedDict`, and Pydantic models according to the role of the data.
- Preserve the declared structure and type information when transforming or passing data between components.

## Generic interfaces and typing

- Define extensible structural interfaces through an explicit generic base.
- Declare the shared contract and type parameters on that base before defining concrete implementations.
- Extend or specialize the base in derived structures. Retain the relevant generic parameters wherever further extension is intended.
- Use protocols, generics, and abstract base classes to define component contracts and interchangeable implementations.
- Use generic bounds to express meaningful requirements on an implementation through the protocol or abstract interface declaring its required capabilities.
- Preserve relationships between generic parameters throughout class interfaces, function inputs, implementations, method signatures, and return types.
- Keep function and method inputs and outputs precisely typed.
- Treat returning `Any` as an anti-pattern. Preserve the actual type or generic relationship instead.
- Strong typing must hold throughout the implementation, not merely appear on its final output signature.

## Mixins and combined contracts

- Define mixin requirements and provided capabilities through generic protocols or abstract interfaces before their concrete implementations.
- Make the functionality required from other participating classes explicit.
- Define the combined contract when multiple mixins contribute to a class, including the capabilities and interactions the resulting class relies on.
- Ensure generic bounds reflect those required capabilities.

## Strategies and component assembly

- Prefer the strategy pattern for interchangeable behavior in most cases.
- In particular, prefer explicit strategy objects when constructing and initializing components.
- Select behavior by assembling components that satisfy declared contracts.
- Use middleware and dependency injection where appropriate; they may work alongside strategies.

## Configuration and command-line interfaces

- Use Pydantic Settings for configuration.
- Define configuration arguments structurally and give them precise types.
- Implement command-line interfaces through Pydantic Settings and its `CliApp` facilities.
- Do not implement CLI interfaces through handwritten `argparse` parsing.
- Prefer composition of settings objects when combining configuration.
- Multiple inheritance of settings classes and typed factories that construct settings objects are supported alternatives.
- Keep the resulting configuration structure explicit and preserve its concrete types.
- Keep any additional configuration loading or interpretation tooling minimal and shared.

## File and module structure

- Keep each file focused on one cohesive idea or responsibility.
- Keep files small. Introduce a separate module when introducing a distinct idea or responsibility.
- Put base classes and interfaces in a dedicated module, such as `base.py`, within the relevant package.
- Give each concrete component implementing an interface its own module.
- Put functionality shared by multiple implementations in a separate, focused module that those implementations reuse.

## Packaging and environments

- Use `uv` as the preferred Python packaging and project environment manager.
- Manage project dependencies, virtual environments, and the dependency lockfile through `uv`.
- Run project commands through the environment managed by `uv`.

## Project initialization

Set up the following as part of project initialization:

- Development dependencies and configuration for the required quality tools.
- A pre-commit configuration and installed commit hooks.
- Ruff formatting and lint checks.
- Radon complexity analysis.
- Bandit Python security checks.
- Hadolint checks for Dockerfiles, where applicable.
- Static type checking.
- pytest configuration and a dedicated `tests/` directory.

### Formatting and linting

- Use `ruff format` for Python formatting.
- Use `ruff check` for Python lint checks.

### Complexity

- Use Radon to analyze complexity.
- Keep any complexity thresholds explicit in the project's configuration.

### Security

- Use Bandit for Python security checks.

### Dockerfiles

- Use Hadolint to lint Dockerfiles when the project contains them.

### Static type checking

- Include a static type checker in the project's quality checks.
- Prefer `ty` for new projects. `basedpyright` and `mypy` are alternatives where project requirements call for them.
- Configure the selected checker to enforce the typing requirements in this document.

## Testing

- Use pytest as the test framework.
- Keep tests in a dedicated `tests/` directory.
- Organize test modules by the functionality they exercise, keeping files focused.
- Run the applicable configured quality checks and tests when completing implementation work.
- State which checks ran and report any failures or checks that could not be run.

