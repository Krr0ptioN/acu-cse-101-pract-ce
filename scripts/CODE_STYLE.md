# Scripts code style

## Make workflows read like workflows

Write orchestration methods as short sequences of intention-level calls. Move detailed
parsing, command construction, state transitions, and retry handling into focused helpers
whose names explain the operation.

```python
def commit_changes(self, changed_lines: list[str], verbose: bool = False) -> bool:
    branch = self._ensure_branch_is_workspace(verbose)
    self._stage_exercises()
    summary = self._summarize_changed_files(changed_lines)
    if not self._commit_exercise_changes(self._auto_commit_message(summary)):
        return False
    self._log_auto_commit(summary, verbose)
    self._push_exercise_changes(branch, summary, verbose)
    return True
```

## Helper boundaries

- Extract a helper when it hides a meaningful operation or protocol, such as preparing a
  submission branch, restoring the selected exercise week, recovering a failed merge, or
  dispatching a GitHub fallback operation.
- Keep each method at one level of abstraction. A workflow method should not mix a
  high-level action with command flags, string parsing, path manipulation, or response
  decoding.
- Prefer specific names such as `_fetch_course_main`, `_restore_selected_week`, and
  `_create_or_update_submission_pr` over names such as `_run_git`, `_process`, or
  `_handle_step`.
- Avoid wrappers that only rename one obvious call without isolating meaningful logic.
  Keep cohesive command sequences together when splitting them would make control flow
  harder to follow.
- Keep error handling with the operation that can interpret the error. Preserve the
  caller-visible failure and retry behavior during refactors.
- When the same validation or external-payload interpretation appears in several
  workflows, move it to a focused class at its owning boundary and keep each caller's
  distinct policy and error message at the call site. Do not create a general-purpose
  validation or environment service for unrelated checks.

## Git and GitHub operations

- Application code should not execute `subprocess`, invoke `git` directly, or issue HTTP
  requests. It should use the injected integration ports.
- Keep student branch selection and switching in `StudentWorkspace`; automation workflows
  should request the selected workspace branch instead of checking Git state themselves.
- Git/GitHub adapters may contain command details, but multi-step procedures should be
  grouped behind methods or command objects named after the operation they perform.
- Do not let GitHub adapters depend on Git adapters. Keep their transports independent.
- Avoid spreading one operation's command details across unrelated layers.

## Dependency injection

- Use Wireup's `@injectable` decorators for services, adapters, and port bindings.
- Put an adapter's port provider beside that adapter and a service's provider beside that
  service. Keep `core/setup.py` limited to package scanning, runtime config, container
  lifetime, and shared setup helpers.
- Keep runtime values explicit in Wireup config; do not hide them in global mutable state.
- Annotate `@contextmanager` functions with `Generator[YieldType, SendType, ReturnType]`
  so modern type checkers recognize the generator context-manager protocol.
- Put reusable startup checks in focused guards and run them before test runners, Git
  commands, API calls, or other workflow side effects. Use injected guards for service
  workflows and environment decorators for CLI prerequisites.
- Use Wireup's `wrap_with_dependencies` only at functions called through a Wireup
  injection site; direct service method calls should receive guards through constructors.

## Logging

- Route workflow and CLI messages through the injected `LoggerPort`; keep message text
  at the call site and formatting in the Rich console adapter.
- Use `logger.group(title)` for a cohesive operation such as processing one pull request.
  Groups may nest and should contain the operation's existing log messages without
  duplicating status text in the group title.
- Keep persistent machine-readable outputs and daemon log files plain text; Rich is for
  terminal presentation only.

## Behavior and verification

- Treat existing tests as behavior contracts before extracting helpers.
- Preserve command order, branches, return values, messages, and cleanup paths unless the
  task explicitly changes them.
- Add tests for uncovered branches before changing those branches.
- Run targeted tests, the full `tests/` suite, Ruff on changed files, and
  `git diff --check` after the refactor.
