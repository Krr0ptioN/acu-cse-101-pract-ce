"""Week selection, local grading, and student submission services."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

from wireup import Inject, injectable

from ...application.config import COURSE_REPOSITORY
from ...application.logging import LoggerPort
from ...domain.identity import StudentIdentity
from ...integrations.git.ports import (
    LocalGitRepositoryPort,
    StudentWorkspacePort,
    WorkspaceLockFactoryPort,
)
from ...integrations.github.ports import (
    SubmissionCatalogRepositoryPort,
    SubmissionRepositoryPort,
)
from ...integrations.github.repository_metadata import GitHubRepositoryMetadata
from ...integrations.process.ports import ChallengeTestPort
from ..preflight import GitHubAuthenticationGuard


class ExerciseCatalog:
    """Discover available exercises and the weeks already submitted to a fork."""

    def __init__(self, repo_dir: str | Path, git: LocalGitRepositoryPort,
                 github: SubmissionCatalogRepositoryPort):
        self.repo_dir = Path(repo_dir)
        self.git = git
        self.github = github

    def available(self) -> list[str]:
        exercises = self.repo_dir / "exercises"
        return sorted(
            path.name for path in exercises.glob("week_*") if path.is_dir()
        ) if exercises.is_dir() else []

    def unsubmitted(self) -> list[str]:
        origin = self.git.checked(["remote", "get-url", "origin"], self.repo_dir).stdout.strip()
        fork = self.github.repository_for_remote(origin)
        branches = self.github.branches(fork["nameWithOwner"])
        submitted = {
            branch["name"][len("submit/"):]
            for branch in branches if branch.get("name", "").startswith("submit/")
        }
        return [week for week in self.available() if week not in submitted]

    def resolve(self, requested: str) -> str:
        for week in self.available():
            if requested == week or requested in week:
                return week
        raise ValueError(f"Week '{requested}' not found in {self.available()}")

    def detect(self, requested: str | None = None, file_path: str | None = None) -> str:
        weeks = self.available()
        if not weeks:
            raise RuntimeError("No week directories found in exercises/")
        if requested:
            return self.resolve(requested)
        if file_path:
            normalized = os.path.normpath(file_path).replace("\\", "/")
            for week in weeks:
                if f"exercises/{week}" in normalized:
                    return week
        status = self.git.run(["status", "--porcelain", "exercises/"], self.repo_dir)
        if status.returncode == 0 and status.stdout.strip():
            modified = {
                week for week in weeks
                if any(f"exercises/{week}" in line.replace("\\", "/")
                       for line in status.stdout.splitlines())
            }
            if len(modified) == 1:
                return next(iter(modified))
        newest_week, newest_mtime = None, -1.0
        for week in weeks:
            for path in (self.repo_dir / "exercises" / week).rglob("*.py"):
                if "__pycache__" in path.parts or path.name.startswith("test_"):
                    continue
                try:
                    if path.stat().st_mtime > newest_mtime:
                        newest_week, newest_mtime = week, path.stat().st_mtime
                except OSError:
                    continue
        return newest_week or weeks[0]


class WeekSelectionStrategy(ABC):
    """Strategy interface for choosing the exercise week to submit."""

    @abstractmethod
    def select(self, catalog: ExerciseCatalog) -> str:
        raise NotImplementedError


class ExplicitWeekSelection(WeekSelectionStrategy):
    def __init__(self, week: str):
        self.week = week

    def select(self, catalog: ExerciseCatalog) -> str:
        return catalog.resolve(self.week)


class InteractiveWeekSelection(WeekSelectionStrategy):
    def __init__(self, input_fn: Callable[[str], str] = input, output: Callable[[str], None] = print):
        self.input_fn = input_fn
        self.output = output

    def select(self, catalog: ExerciseCatalog) -> str:
        weeks = catalog.unsubmitted()
        if not weeks:
            raise RuntimeError("All available exercise weeks already have submissions.")
        self.output("\n=== Select an unsubmitted week ===")
        for index, week in enumerate(weeks, 1):
            self.output(f"  [{index}] {week}")
        while True:
            try:
                choice = int(self.input_fn(f"\nEnter choice [1-{len(weeks)}]: ").strip())
                if 1 <= choice <= len(weeks):
                    return weeks[choice - 1]
            except ValueError:
                pass
            self.output(f"Please enter a number from 1 to {len(weeks)}.")


class NonInteractiveWeekSelection(WeekSelectionStrategy):
    def select(self, catalog: ExerciseCatalog) -> str:
        weeks = catalog.unsubmitted()
        if not weeks:
            raise RuntimeError("All available exercise weeks already have submissions.")
        raise RuntimeError(
            "Unsubmitted weeks: " + ", ".join(weeks)
            + "\nRun again with --week <week_name> to choose one."
        )


class DetectedWeekSelection(WeekSelectionStrategy):
    """Retain active-file and modified-file week detection for explicit use."""

    def __init__(self, requested: str | None = None, file_path: str | None = None):
        self.requested = requested
        self.file_path = file_path

    def select(self, catalog: ExerciseCatalog) -> str:
        return catalog.detect(self.requested, self.file_path)


@injectable
class SubmissionService:
    """Create a week-specific snapshot and PR without disturbing workspace work."""

    def __init__(self, repo_dir: Annotated[Path, Inject(config="repo_dir")], *, git: LocalGitRepositoryPort,
                 github: SubmissionRepositoryPort,
                 workspace: StudentWorkspacePort,
                 lock_factory: WorkspaceLockFactoryPort,
                 logger: LoggerPort,
                 course: str = COURSE_REPOSITORY):
        self.repo_dir = Path(repo_dir)
        self.git = git
        self.github = github
        self.workspace = workspace
        self.lock_factory = lock_factory
        self.logger = logger
        self.course = course
        self.catalog = ExerciseCatalog(self.repo_dir, self.git, self.github)

    def submit(self, week: str) -> None:
        with self.lock_factory(self.repo_dir, self.git):
            self._submit_locked(week)

    def _submit_locked(self, week: str) -> None:
        username, target_base = self._validate_submission_target(week)
        self._prepare_submission_workspace(username)
        original_branch = self.git.current_branch(self.repo_dir)
        source = self.git.checked(["rev-parse", "HEAD"], self.repo_dir).stdout.strip()
        branch_name = f"submit/{week}"
        self._announce_submission(username, branch_name, target_base)
        self._fetch_submission_sources(username, target_base)

        try:
            if not self._commit_selected_week(week, source, branch_name):
                return
            self._push_submission_branch(branch_name)
            self._create_or_update_submission_pr(week, username, branch_name, target_base)
        finally:
            self.git.checked(["checkout", original_branch], self.repo_dir)

    def _validate_submission_target(self, week: str) -> tuple[str, str]:
        if week not in self.catalog.available():
            raise RuntimeError("Unknown exercise week.")
        origin = self.git.checked(["remote", "get-url", "origin"], self.repo_dir).stdout.strip()
        fork = self.github.repository_for_remote(origin)
        metadata = GitHubRepositoryMetadata(fork)
        if not metadata.is_fork or not metadata.has_parent(self.course):
            raise RuntimeError("Submit from your personal fork of the course repository.")
        username = StudentIdentity.validate(fork["owner"]["login"])

        target_base = username
        try:
            target_base = username if self.github.branch_exists(self.course, username) else "main"
        except RuntimeError:
            target_base = "main"
        return username, target_base

    def _prepare_submission_workspace(self, username: str) -> None:
        self.workspace.ensure_identity(self.repo_dir)
        self.workspace.switch_to_workspace(self.repo_dir)
        self.workspace.save_exercises(self.repo_dir, "Pre-submission snapshot")
        self.git.run(["config", "core.filemode", "false"], self.repo_dir)
        self.git.run(["checkout", "HEAD", "--", "scripts/"], self.repo_dir)
        self.github.configure_git(username)

    def _announce_submission(self, username: str, branch_name: str, target_base: str) -> None:
        self.logger.info(f"Preparing {username}:{branch_name} → {self.course}:{target_base}")

    def _fetch_submission_sources(self, username: str, target_base: str) -> None:
        self.git.checked(["fetch", "origin", "+refs/heads/*:refs/remotes/origin/*"], self.repo_dir)
        upstream_ref = f"refs/heads/{username}" if target_base == username else "refs/heads/main"
        self.git.checked([
            "fetch", f"https://github.com/{self.course}.git", upstream_ref
        ], self.repo_dir)


    def _commit_selected_week(self, week: str, source: str, branch_name: str) -> bool:
        self.git.checked(["checkout", "-B", branch_name, "FETCH_HEAD"], self.repo_dir)
        self.git.checked([
            "restore", f"--source={source}", "--staged", "--worktree", "--",
            f"exercises/{week}",
        ], self.repo_dir)
        changed = self.git.checked(["diff", "--cached", "--name-only"], self.repo_dir).stdout.strip()
        if not changed:
            self.logger.info("This week's files already match your course branch; nothing new to submit.")
            return False
        self.git.checked(["commit", "-m", f"Submission: {week}"], self.repo_dir)
        return True

    def _push_submission_branch(self, branch_name: str) -> None:
        try:
            self.git.checked([
                "push", "--force-with-lease", "origin", f"HEAD:refs/heads/{branch_name}"
            ], self.repo_dir)
        except RuntimeError as error:
            message = str(error)
            if "Permission to" in message or "403" in message or "denied" in message.lower():
                raise RuntimeError(
                    f"{message}\nGitHub rejected the push. Check `gh auth status` and sign in "
                    "with an account that can write to your fork, then run `gh auth setup-git` "
                    "and retry."
                ) from error
            raise

    def _create_or_update_submission_pr(
        self, week: str, username: str, branch_name: str, target_base: str
    ) -> None:
        existing = self.github.open_submission_pull_requests(
            self.course, f"{username}:{branch_name}"
        )
        if existing:
            pr = existing[0]
            if pr["base"]["ref"] != target_base and target_base == username:
                self.github.update_pull_request_base(self.course, pr["number"], username)
            self.logger.success(f"Submission updated: {pr['html_url']}")
            return
        body = (
            f"Automated submission for `{week}`.\n\nLocal challenge tests passed. "
            f"Merge into `{username}` to retain this student's work.\n"
        )
        created = self.github.create_pull_request(
            self.course, f"Submission: {week} ({username})",
            f"{username}:{branch_name}", target_base, body,
        )
        self.logger.success(f"Submission successful: {created['html_url']}")


@injectable
class SubmissionWorkflow:
    """Coordinate week selection, challenge tests, and submission as a facade."""

    def __init__(self, repo_dir: Annotated[Path, Inject(config="repo_dir")], *, service: SubmissionService,
                 test_runner: ChallengeTestPort, auth_guard: GitHubAuthenticationGuard):
        self.repo_dir = Path(repo_dir)
        self.service = service
        self.test_runner = test_runner
        self.auth_guard = auth_guard

    def run(self, week: str, *, test_only: bool = False) -> bool:
        if not test_only:
            self.auth_guard.require(
                "GitHub authentication is required to submit. "
                "Login with `gh auth login` or export GH_TOKEN."
            )
        if not self.test_runner.run(self.repo_dir, week):
            return False
        if not test_only:
            self.service.submit(week)
        return True
