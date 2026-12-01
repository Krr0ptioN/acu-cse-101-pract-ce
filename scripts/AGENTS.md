# Scripts workspace instructions

These instructions apply to files under `scripts/`. Read [CODE_STYLE.md](CODE_STYLE.md)
for the project's detailed method and refactoring conventions.

## Refactoring workflow

- Before a cleanup, write down the behavior to preserve and the intended extractions.
- Run the narrowest existing regression tests before editing. Add coverage first if a
  behavior branch lacks a test.
- Keep edits focused on the responsible module and preserve observable behavior,
  including Git branch state, return values, exceptions, output, and retry behavior.
- Refactor one workflow at a time, then run its targeted tests before moving on.

## Code boundaries

- Keep `main()` functions concerned with argument parsing, setup, and result reporting.
- Keep application services focused on use-case decisions and sequence. Give lower-level
  Git/GitHub operations intention-revealing names at their owning boundary.
- Route Git process execution through `integrations/git`; keep GitHub CLI/API transport
  inside `integrations/github`; keep subprocess test and helper execution in
  `integrations/process`.
- Put Wireup decorators and providers next to the services or adapters they register.
  `core/setup.py` owns container creation, runtime configuration, and shared setup helpers;
  do not move all providers into a central registry.
- Do not add compatibility re-export modules. Import from the owning package/module.

## Validation

- Run targeted tests for each changed workflow, then the full `tests/` suite.
- Run Ruff on changed files and `git diff --check` before reporting completion.
- Prefix shell commands with `rtk` as required by the workspace instructions.
