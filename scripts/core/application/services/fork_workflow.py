"""Install and activate scheduled synchronization in a student's fork."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Annotated

from wireup import Inject, injectable

from ...application.config import COURSE_REPOSITORY
from ...integrations.git.ports import ForkBranchSyncPort, LocalGitRepositoryPort
from ...integrations.github.ports import ForkWorkflowRepositoryPort
from ..preflight import GitHubAuthenticationGuard


@injectable
class ForkWorkflowInstaller:
    """Enable Actions and install the course-sync workflow on a validated fork."""

    def __init__(
        self,
        repo_dir: Annotated[Path, Inject(config="repo_dir")],
        github: ForkWorkflowRepositoryPort,
        *,
        git: LocalGitRepositoryPort,
        synchronizer: ForkBranchSyncPort,
        auth_guard: GitHubAuthenticationGuard,
        course: str = COURSE_REPOSITORY,
    ):
        self.repo_dir = Path(repo_dir)
        self.github = github
        self.git = git
        self.synchronizer = synchronizer
        self.auth_guard = auth_guard
        self.course = course

    def install(self) -> None:
        origin = self.git.checked(["remote", "get-url", "origin"], self.repo_dir).stdout.strip()
        if not origin.startswith(("https://github.com/", "git@github.com:")):
            return
        slug = (
            origin.removeprefix("https://github.com/")
            .removeprefix("git@github.com:").removesuffix(".git")
        )
        if slug.lower() == self.course.lower():
            return

        self.auth_guard.require(
            "GitHub authentication is required to enable scheduled course sync."
        )
        metadata = self.github.repository(slug)
        if metadata.get("parent", {}).get("full_name", "").lower() != self.course.lower():
            raise RuntimeError("Scheduled sync requires a direct fork of the course repository.")

        with tempfile.TemporaryDirectory(prefix="enable-course-sync-") as directory:
            self.synchronizer.synchronize(
                directory, f"https://github.com/{self.course}.git", origin
            )
        settings = self.github.actions_permissions(slug)
        if not settings["enabled"]:
            self.github.actions_permissions(slug, enabled=True)
        self.github.enable_workflow(slug, "course-sync.yml")
