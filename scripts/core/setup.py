"""Wireup composition root and shared integration setup helpers."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import wireup

from .application import services as application_services
from .application.config import COURSE_REPOSITORY
from .application.services.review import DEFAULT_COMMENT
from .integrations import console, git, github, process
from .integrations.git.ports import WorkspaceLockFactoryPort
from .integrations.git.repository import GitCommandRunner, StudentWorkspace
from .integrations.github.repository import GitHubRepository


@dataclass(frozen=True)
class GitSetup:
    """Common local Git adapters shared by command entrypoints."""

    runner: GitCommandRunner
    workspace: StudentWorkspace
    lock_factory: WorkspaceLockFactoryPort


def setup_git(container: wireup.SyncContainer) -> GitSetup:
    """Resolve the Git runner, student workspace, and workspace lock factory."""
    return GitSetup(
        runner=container.get(GitCommandRunner),
        workspace=container.get(StudentWorkspace),
        lock_factory=container.get(WorkspaceLockFactoryPort),
    )


def setup_github(container: wireup.SyncContainer) -> GitHubRepository:
    """Resolve the configured GitHub repository adapter."""
    return container.get(GitHubRepository)


@contextmanager
def setup_container(
    repo_dir: str | Path,
    *,
    github_token: str | None = None,
    course_sync_token: str | None = None,
    course_repository: str = COURSE_REPOSITORY,
    pull_request_repository: str = COURSE_REPOSITORY,
    review_comment: str = DEFAULT_COMMENT,
    branches_only: bool = False,
    verbose: bool = False,
) -> Generator[wireup.SyncContainer, None, None]:
    """Create the decorated dependency graph and close its resources on exit."""
    container = wireup.create_sync_container(
        injectables=[application_services, console, git, github, process],
        config={
            "repo_dir": Path(repo_dir),
            "github_token": github_token,
            "course_sync_token": course_sync_token,
            "course_repository": course_repository,
            "pull_request_repository": pull_request_repository,
            "review_comment": review_comment,
            "branches_only": branches_only,
            "verbose": verbose,
        },
    )
    try:
        yield container
    finally:
        container.close()
