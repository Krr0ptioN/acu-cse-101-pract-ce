"""Git adapter composing the focused course synchronization commands."""

from __future__ import annotations

from pathlib import Path

from wireup import injectable

from .course_sync_commands import (
    ConfigureCourseWorkspaceCommand,
    FetchCourseUpdatesCommand,
    MergeCourseUpdatesCommand,
    MergeForkWorkspaceCommand,
    PushWorkspaceCommand,
)
from .ports import CourseSyncRepositoryPort, LocalGitRepositoryPort


@injectable
class CourseSyncRepository:
    """Coordinate repository-level commands without exposing Git details inward."""

    def __init__(self, git: LocalGitRepositoryPort):
        self.git = git

    def synchronize(self, repo_dir: str | Path, workspace_branch: str) -> None:
        repo_dir = Path(repo_dir)
        for command in (
            ConfigureCourseWorkspaceCommand,
            FetchCourseUpdatesCommand,
            MergeCourseUpdatesCommand,
        ):
            command(self.git, repo_dir).execute()

        MergeForkWorkspaceCommand(self.git, repo_dir, workspace_branch).execute()

    def backup_workspace(self, repo_dir: str | Path, workspace_branch: str) -> None:
        repo_dir = Path(repo_dir)
        PushWorkspaceCommand(self.git, repo_dir, workspace_branch).execute()


@injectable
def provide_course_sync_repository(
    repository: CourseSyncRepository,
) -> CourseSyncRepositoryPort:
    return repository
