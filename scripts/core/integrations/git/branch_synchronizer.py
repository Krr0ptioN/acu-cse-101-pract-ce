"""Adapter that merges published course branches into student forks."""

from __future__ import annotations

import os
from pathlib import Path

from wireup import injectable

from .ports import ForkBranchSyncPort
from .repository import GitCommandRunner


class ForkBranchSynchronizer:
    """Merge course main into fork main/workspace and atomically push both."""

    def __init__(self, git: GitCommandRunner | None = None):
        self.git = git or GitCommandRunner()

    def _git(self, repo: Path, *arguments: str) -> str:
        env = os.environ.copy()
        if env.get("COURSE_SYNC_TOKEN"):
            env["GH_TOKEN"] = env["COURSE_SYNC_TOKEN"]
        result = self.git.checked(
            ["-c", "core.hooksPath=/dev/null", "-C", str(repo), *arguments],
            repo, env=env,
        )
        return result.stdout.strip()

    def synchronize(self, repo: str | Path, course_url: str, fork_url: str) -> None:
        repo = Path(repo)
        repo.mkdir(parents=True, exist_ok=True)
        self._initialize_sync_repository(repo, course_url, fork_url)
        self._fetch_course_branches(repo)
        self._synchronize_main_branch(repo)
        self._synchronize_workspace_branch(repo)
        self._push_synchronized_branches(repo)

    def _initialize_sync_repository(self, repo: Path, course_url: str, fork_url: str) -> None:
        self._git(repo, "init")
        self._git(repo, "config", "user.name", "Course Sync Bot")
        self._git(repo, "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
        self._git(repo, "remote", "add", "origin", fork_url)
        self._git(repo, "remote", "add", "course", course_url)

    def _fetch_course_branches(self, repo: Path) -> None:
        self._git(repo, "fetch", "origin", "+refs/heads/*:refs/remotes/origin/*")
        self._git(repo, "fetch", "course", "+refs/heads/main:refs/remotes/course/main")

    def _synchronize_main_branch(self, repo: Path) -> None:
        self._git(repo, "checkout", "-b", "main", "refs/remotes/origin/main")
        self._git(repo, "merge", "-X", "ours", "refs/remotes/course/main", "-m", "Sync course main")

    def _synchronize_workspace_branch(self, repo: Path) -> None:
        refs = self._git(
            repo, "for-each-ref", "--format=%(refname)", "refs/remotes/origin/workspace"
        ).splitlines()
        workspace = "refs/remotes/origin/workspace" if refs else "refs/remotes/origin/main"
        self._git(repo, "checkout", "-b", "workspace", workspace)
        self._git(repo, "merge", "-X", "ours", "main", "-m", "Sync published course materials")

    def _push_synchronized_branches(self, repo: Path) -> None:
        self._git(
            repo, "push", "--atomic", "origin", "main:refs/heads/main",
            "workspace:refs/heads/workspace",
        )


@injectable
def provide_fork_branch_sync(
    git: GitCommandRunner,
) -> ForkBranchSyncPort:
    return ForkBranchSynchronizer(git)
