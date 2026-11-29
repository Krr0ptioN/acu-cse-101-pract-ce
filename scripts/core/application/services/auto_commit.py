"""Background watcher that commits student edits and synchronizes course updates."""

from __future__ import annotations

import datetime
import os
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Self

from wireup import Inject, injectable

from ...integrations.git.repository import (
    GitCommandRunner,
    StudentWorkspace,
    WorkspaceLock,
)

WATCH_INTERVAL_SECONDS = 3.0
COURSE_SYNC_INTERVAL_SECONDS = 300.0


class AutoCommitDaemon:
    """Watch a workspace, auto-save edits, and retry transient sync failures."""

    def __init__(
        self,
        repo_dir: Annotated[Path, Inject(config="repo_dir")],
        *,
        git: GitCommandRunner | None = None,
        workspace: StudentWorkspace | None = None,
        sync_command: Callable[[str, bool], bool] | None = None,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        workspace_lock: Callable[[str | Path, GitCommandRunner], WorkspaceLock] | None = None,
        output: Callable[[str], None] = print,
        verbose: Annotated[bool, Inject(config="verbose")] = False,
        watch_interval: float = WATCH_INTERVAL_SECONDS,
        sync_interval: float = COURSE_SYNC_INTERVAL_SECONDS,
    ):
        self.repo_dir = Path(repo_dir)
        self.git = git or GitCommandRunner()
        self.workspace = workspace or StudentWorkspace(self.git)
        self.sync_command = sync_command or self.synchronize_course
        self.monotonic = monotonic
        self.sleep = sleep
        self.workspace_lock = workspace_lock or WorkspaceLock
        self.output = output
        self.verbose = verbose
        self.watch_interval = watch_interval
        self.sync_interval = sync_interval
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def is_git_repo(self) -> bool:
        result = self.git.run(["rev-parse", "--is-inside-work-tree"], self.repo_dir)
        return result.returncode == 0 and result.stdout.strip() == "true"

    def changed_files(self) -> list[str]:
        result = self.git.run(["status", "--porcelain", "exercises/"], self.repo_dir)
        if result.returncode:
            return []
        return [line.strip() for line in result.stdout.splitlines() if line.strip()]

    def log(self, message: str, verbose: bool = False) -> None:
        git_dir = self.git.run(["rev-parse", "--absolute-git-dir"], self.repo_dir)
        if git_dir.returncode == 0:
            try:
                with open(Path(git_dir.stdout.strip()) / "auto_commit.log", "a", encoding="utf-8") as log_file:
                    now = datetime.datetime.now(datetime.timezone.utc).astimezone()
                    log_file.write(f"[{now:%Y-%m-%d %H:%M:%S}] {message}\n")
            except OSError:
                pass
        if verbose:
            self.output(message)

    def _ensure_branch_is_workspace(self, verbose: bool = False) -> str:
        branch = self.git.current_branch(self.repo_dir)
        if branch == "main":
            result = self.git.run(["checkout", "workspace"], self.repo_dir)
            if result.returncode:
                self.git.run(["checkout", "-b", "workspace"], self.repo_dir)
            branch = "workspace"

            self.log(
                "Switched from 'main' to 'workspace' branch to keep main clean.",
                verbose
            )
        return branch

    def commit_changes(self, changed_lines: list[str], verbose: bool = False) -> bool:
        try:
            branch = self._ensure_branch_is_workspace(verbose)
            self._stage_exercises()
            summary = self._summarize_changed_files(changed_lines)
            message = self._auto_commit_message(summary)

            if not self._commit_exercise_changes(message):
                return False
            self.log(f"Auto-saved: {summary}", verbose)
            self._push_exercise_changes(branch, summary, verbose)
            return True
        except OSError:
            return False

    def _stage_exercises(self) -> None:
        self.git.run(["add", "exercises/"], self.repo_dir)

    @staticmethod
    def _summarize_changed_files(changed_lines: list[str]) -> str:
        filenames = []
        for line in changed_lines:
            parts = line.split(maxsplit=1)
            if len(parts) == 2:
                filenames.append(os.path.basename(parts[1]))

        summary = ", ".join(filenames[:3])
        if len(filenames) > 3:
            summary += f" and {len(filenames) - 3} more"
        return summary

    @staticmethod
    def _auto_commit_message(summary: str) -> str:
        now = datetime.datetime.now(datetime.timezone.utc).astimezone()
        return f"Auto-save: {summary} ({now:%Y-%m-%d %H:%M:%S})"

    def _commit_exercise_changes(self, message: str) -> bool:
        result = self.git.run(["commit", "-m", message], self.repo_dir)
        return result.returncode == 0

    def _push_exercise_changes(self, branch: str, summary: str, verbose: bool) -> None:
        result = self.git.run(
            ["push", "origin", f"HEAD:refs/heads/{branch}"], self.repo_dir
        )
        if result.returncode:
            self.log(f"Auto-push will retry later: {result.stderr.strip()}", verbose)
            return
        self.log(f"Auto-pushed {summary} to origin/{branch}", verbose)

    def synchronize_course(self, repo_dir: str | Path | None = None, verbose: bool = False) -> bool:
        repo_dir = Path(repo_dir or self.repo_dir)
        result = subprocess.run(
            [sys.executable, str(repo_dir / "scripts" / "sync_course.py")],
            cwd=repo_dir, capture_output=True, text=True, check=False,
        )
        if result.returncode:
            self.log(
                f"Course sync will retry: {result.stdout.strip()} {result.stderr.strip()}",
                verbose,
            )
            return False
        self.log("Course materials synchronized automatically.", verbose)
        return True

    def watch(self, verbose: bool = False) -> None:
        self.workspace.ensure_identity(self.repo_dir)
        self.log("Auto-commit daemon started.", verbose)
        next_sync = 0.0
        while not self._stop_event.is_set():
            try:
                if self.is_git_repo():
                    if self.monotonic() >= next_sync:
                        self.sync_command(str(self.repo_dir), verbose)
                        next_sync = self.monotonic() + self.sync_interval
                    changed = self.changed_files()
                    if changed:
                        with self.workspace_lock(self.repo_dir, self.git):
                            self.commit_changes(changed, verbose)
                self.sleep(self.watch_interval)
            except KeyboardInterrupt:
                self.log("Auto-commit daemon stopped.", verbose)
                raise
            except (OSError, RuntimeError) as error:
                self.log(f"Background operation will retry: {error}", verbose)
                self.sleep(self.watch_interval)

    def start(self, verbose: bool | None = None) -> None:
        if self._thread and self._thread.is_alive():
            return

        git_dir = self.git.run(["rev-parse", "--absolute-git-dir"], self.repo_dir)

        if git_dir.returncode:
            return

        self._stop_event.clear()

        active_verbose = self.verbose if verbose is None else verbose

        self._thread = threading.Thread(
            target=self._run, args=(active_verbose,), name="auto-commit-daemon", daemon=True
        )

        self._thread.start()

    def _run(self, verbose: bool) -> None:
        lock = (
            self.workspace_lock(self.repo_dir, self.git)
            if self.workspace_lock is not WorkspaceLock
            else WorkspaceLock(self.repo_dir, self.git, lock_name="course-daemon.lock")
        )
        with lock:
            self.watch(verbose)

    def wait(self) -> None:
        """Wait until the watcher stops; Ctrl+C in the caller remains responsive."""
        if self._thread:
            self._thread.join()

    def end(self) -> None:
        """Request a graceful stop and wait for the watcher to release its lock."""
        self._stop_event.set()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join()

    def __enter__(self) -> Self:
        self.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> bool:
        self.end()
        return False


@injectable
def provide_auto_commit_daemon(
    repo_dir: Annotated[Path, Inject(config="repo_dir")],
    git: GitCommandRunner,
    workspace: StudentWorkspace,
    verbose: Annotated[bool, Inject(config="verbose")],
) -> AutoCommitDaemon:
    return AutoCommitDaemon(repo_dir, git=git, workspace=workspace, verbose=verbose)
