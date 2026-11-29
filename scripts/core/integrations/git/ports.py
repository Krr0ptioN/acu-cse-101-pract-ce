"""Git ports consumed by application services."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class ForkBranchSyncPort(Protocol):
    def synchronize(self, repo: str, course_url: str, fork_url: str) -> None: ...


class CourseSyncRepositoryPort(Protocol):
    def synchronize(self, repo_dir: str | Path, workspace_branch: str) -> None: ...

    def backup_workspace(self, repo_dir: str | Path, workspace_branch: str) -> None: ...


class LocalGitRepositoryPort(Protocol):
    def run(self, arguments: list[str], cwd: str | Path, **options): ...

    def checked(self, arguments: list[str], cwd: str | Path, **options): ...

    def current_branch(self, repo_dir: str | Path) -> str: ...


class StudentWorkspacePort(Protocol):
    def prepare_for_course_sync(self, repo_dir: str | Path, upstream_url: str): ...

    def ensure_identity(self, repo_dir: str | Path) -> None: ...

    def switch_to_workspace(self, repo_dir: str | Path) -> str: ...

    def save_exercises(self, repo_dir: str | Path, message: str) -> bool: ...


class WorkspaceLockFactoryPort(Protocol):
    def __call__(self, repo_dir: str | Path, git: LocalGitRepositoryPort, **options): ...
