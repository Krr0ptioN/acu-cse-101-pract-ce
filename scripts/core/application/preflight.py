"""Reusable guards that validate runtime prerequisites before workflows run."""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from functools import wraps

from wireup import injectable

from ..integrations.github.ports import GitHubAuthenticationPort


class EnvironmentPreflightError(RuntimeError):
    """A required process environment value is missing or empty."""


class EnvironmentGuard:
    """Check required environment values before starting a command workflow."""

    def __init__(self, environment: Mapping[str, str] | None = None):
        self.environment = os.environ if environment is None else environment

    def require(self, *names: str) -> dict[str, str]:
        missing = [name for name in names if not self.environment.get(name, "").strip()]
        if missing:
            raise EnvironmentPreflightError(
                "Required environment variables are missing: " + ", ".join(missing)
            )
        return {name: self.environment[name] for name in names}


def requires_environment(
    *names: str,
    on_error: Callable[[str], None] | None = None,
) -> Callable[[Callable[..., int]], Callable[..., int]]:
    """Stop a CLI entrypoint before its body when required values are absent."""

    def decorate(entrypoint: Callable[..., int]) -> Callable[..., int]:
        @wraps(entrypoint)
        def guarded_entrypoint(*args, **kwargs) -> int:
            try:
                EnvironmentGuard().require(*names)
            except EnvironmentPreflightError as error:
                message = f"Environment preflight failed: {error}"
                if on_error is None:
                    import sys

                    print(message, file=sys.stderr)
                else:
                    on_error(message)
                return 1
            return entrypoint(*args, **kwargs)

        return guarded_entrypoint

    return decorate


class GitHubAuthenticationRequired(RuntimeError):
    """A workflow cannot start because GitHub authentication is unavailable."""


@injectable
class GitHubAuthenticationGuard:
    """Require a usable GitHub token before workflows perform work."""

    def __init__(self, github: GitHubAuthenticationPort):
        self.github = github

    def require(self, message: str = "GitHub authentication is required.") -> None:
        if not self.github.auth_token():
            raise GitHubAuthenticationRequired(message)
