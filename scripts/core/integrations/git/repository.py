"""Git process and workspace adapters used by automation services."""

from __future__ import annotations

import fcntl
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Self

from wireup import injectable

from .ports import (
    LocalGitRepositoryPort,
    StudentWorkspacePort,
    WorkspaceBranchSelection,
    WorkspaceLockFactoryPort,
)


@injectable
class GitCommandRunner:
    """Adapter around Git subprocess calls with checked and unchecked modes."""

    def __init__(self, run: Callable[..., subprocess.CompletedProcess] | None = None):
        self._run_process = run or subprocess.run

    def run(
        self, arguments: list[str], cwd: str | Path, *, check: bool = False,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess:
        result = self._run_process(
            ["git", *arguments], cwd=str(cwd), capture_output=True,
            text=True, check=False, **({"env": env} if env is not None else {}),
        )
        if check and result.returncode:
            raise RuntimeError(
                result.stderr.strip() or result.stdout.strip() or "Git operation failed."
            )
        return result

    def checked(self, arguments: list[str], cwd: str | Path, *, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        return self.run(arguments, cwd, check=True, env=env)

    def current_branch(self, repo_dir: str | Path) -> str:
        result = self.run(["rev-parse", "--abbrev-ref", "HEAD"], repo_dir)
        return result.stdout.strip() or "main"


class WorkspaceLock:
    """Non-blocking process lock for saves, submissions, and course syncs."""

    def __init__(self, repo_dir: str | Path, git: GitCommandRunner,
                 lock_name: str = "course-workspace.lock"):
        self.repo_dir = Path(repo_dir)
        self.git = git
        self.lock_name = lock_name
        self._lock_file = None

    def __enter__(self) -> Self:
        git_dir = self.git.checked(
            ["rev-parse", "--absolute-git-dir"], self.repo_dir
        ).stdout.strip()
        self._lock_file = open(Path(git_dir) / self.lock_name, "a")
        try:
            fcntl.flock(self._lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            self._lock_file.close()
            self._lock_file = None
            raise RuntimeError(
                "Another course operation is running; synchronization will retry."
            ) from error
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> bool:
        if self._lock_file is not None:
            fcntl.flock(self._lock_file, fcntl.LOCK_UN)
            self._lock_file.close()
            self._lock_file = None
        return False


@injectable
class StudentWorkspace:
    """Operations on the persistent student workspace branch and identity."""

    def __init__(
        self,
        git: GitCommandRunner,
        *,
        work_branch: str = "workspace",
        user_name: str = "CSE 101 Student",
        user_email: str = "student@cse101.acibadam.edu.tr",
    ):
        self.git = git
        self.work_branch = work_branch
        self.user_name = user_name
        self.user_email = user_email

    def ensure_identity(self, repo_dir: str | Path) -> None:
        try:
            name = self.git.run(["config", "user.name"], repo_dir)
            if not name.stdout.strip():
                self.git.run(["config", "user.name", self.user_name], repo_dir)
                self.git.run(["config", "user.email", self.user_email], repo_dir)
        except OSError:
            return

    def prepare_for_course_sync(
        self, repo_dir: str | Path, upstream_url: str
    ) -> tuple[str, bool]:
        """Validate/configure workspace state and return branch plus save status."""
        self.ensure_identity(repo_dir)
        self._ensure_remote(repo_dir, "upstream", upstream_url)
        branch = self.switch_to_workspace(repo_dir).branch
        saved = self.save_exercises(repo_dir, "Auto-save before course sync")
        return branch, saved

    def _ensure_remote(self, repo_dir: str | Path, name: str, url: str) -> None:
        current = self.git.run(["remote", "get-url", name], repo_dir)
        if current.returncode:
            self.git.checked(["remote", "add", name, url], repo_dir)
        elif current.stdout.strip() != url:
            self.git.checked(["remote", "set-url", name, url], repo_dir)

    def switch_to_workspace(self, repo_dir: str | Path) -> WorkspaceBranchSelection:
        current = self.git.current_branch(repo_dir)
        if current != "main":
            return WorkspaceBranchSelection(current, switched=False)
        result = self.git.run(["checkout", self.work_branch], repo_dir)
        if result.returncode:
            result = self.git.run(["checkout", "-b", self.work_branch], repo_dir)
        if result.returncode:
            raise RuntimeError(
                result.stderr.strip() or "Unable to open the student workspace."
            )
        return WorkspaceBranchSelection(self.work_branch, switched=True)

    def save_exercises(self, repo_dir: str | Path, message: str) -> bool:
        self.git.checked(["add", "exercises/"], repo_dir)
        status = self.git.checked(["status", "--porcelain", "exercises/"], repo_dir)
        if not status.stdout.strip():
            return False
        self.git.checked(["commit", "-m", message, "--", "exercises/"], repo_dir)
        return True


@injectable
def provide_local_git_repository(git: GitCommandRunner) -> LocalGitRepositoryPort:
    return git


@injectable
def provide_student_workspace_port(workspace: StudentWorkspace) -> StudentWorkspacePort:
    return workspace


@injectable
def provide_workspace_lock_factory() -> WorkspaceLockFactoryPort:
    return WorkspaceLock
