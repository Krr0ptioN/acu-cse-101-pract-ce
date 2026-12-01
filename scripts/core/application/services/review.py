"""Student pull-request verification, review, and merge service."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Annotated

from wireup import Inject, injectable

from ...domain.identity import StudentIdentity
from ...integrations.github.ports import (
    GitHubRequestError,
    PullRequestReviewRepositoryPort,
)
from ...integrations.process.ports import PullRequestVerifierPort
from ..checks import latest_status_checks
from ..logging import LoggerPort
from .course_automation import StudentBranchManager

DEFAULT_COMMENT = "Thank you, good job."


@injectable
class PullRequestReviewService:
    """Verify trusted challenge tests, route PRs, then approve/comment/merge."""

    def __init__(
        self,
        repository: Annotated[str, Inject(config="pull_request_repository")],
        *,
        api: PullRequestReviewRepositoryPort,
        verifier: PullRequestVerifierPort,
        logger: LoggerPort,
        comment: Annotated[str, Inject(config="review_comment")] = DEFAULT_COMMENT,
    ):
        self.repository = repository
        self.api = api
        self.verifier = verifier
        self.logger = logger
        self.comment = comment

    @staticmethod
    def submission_week(pr: dict) -> str | None:
        head_ref = pr.get("headRefName") or pr.get("head", {}).get("ref", "")
        match = re.search(r"(week_\d{2}_[a-z0-9_]+)", head_ref)
        if match:
            return match.group(1)
        for file in pr.get("files") or []:
            path = file.get("path") if isinstance(file, dict) else str(file)
            match = re.search(r"exercises/(week_\d{2}_[a-z0-9_]+)/", path)
            if match:
                return match.group(1)
        return None

    @staticmethod
    def ci_status(pr: dict) -> bool | None:
        checks = latest_status_checks(pr.get("statusCheckRollup") or [])
        failed = {"FAILURE", "TIMED_OUT", "STARTUP_FAILURE", "CANCELLED", "ACTION_REQUIRED"}
        if any((check.get("conclusion") or "").upper() in failed for check in checks):
            return False

        grading_checks = []
        for check in checks:
            name = check.get("name") or check.get("workflowName") or ""
            if "grading" in name.lower() or name.lower() == "grade":
                grading_checks.append((check.get("conclusion") or "").upper())
        if grading_checks:
            return all(conclusion == "SUCCESS" for conclusion in grading_checks)
        return None

    @staticmethod
    def _actions_pending(pr: dict) -> bool:
        pending_states = {"QUEUED", "IN_PROGRESS", "PENDING", "REQUESTED", "WAITING"}
        checks = latest_status_checks(pr.get("statusCheckRollup") or [])
        return any(
            not check.get("conclusion")
            and (check.get("status") or "").upper() in pending_states
            for check in checks
        )

    def route_base(self, number: int, current: str, expected: str) -> bool:
        if current.lower() == expected.lower():
            return True
        try:
            StudentBranchManager(self.api).ensure(self.repository, expected)
            self.api.update_pull_request_base(self.repository, number, expected)
            self.logger.success(f"Re-routed base branch from '{current}' to '{expected}'")
            return True
        except (GitHubRequestError, RuntimeError, ValueError) as error:
            self.logger.error(f"Failed to re-route base branch to '{expected}': {error}")
            return False

    def _github_action(self, action: Callable[[], object]) -> bool:
        try:
            action()
            return True
        except (GitHubRequestError, OSError, RuntimeError, ValueError) as error:
            self.logger.error(f"GitHub action failed: {error}")
            return False

    def approve(self, number: int, message: str) -> bool:
        return self._github_action(
            lambda: self.api.approve_pull_request(self.repository, number, message)
        )

    def comment_on(self, number: int) -> bool:
        return self._github_action(
            lambda: self.api.comment_on_pull_request(self.repository, number, self.comment)
        )

    def squash_merge(self, number: int) -> bool:
        return self._github_action(
            lambda: self.api.merge_pull_request(self.repository, number, "squash")
        )

    def process(
        self,
        pr: dict,
        *,
        dry_run: bool = False,
        require_ci: bool = False,
    ) -> bool:
        number = pr["number"]
        title = pr.get("title", "")
        author = pr.get("author", {}).get("login") or pr.get("user", {}).get("login", "")
        current_base = pr.get("baseRefName") or pr.get("base", {}).get("ref", "")
        with self.logger.group(f"Processing PR #{number}: {title}"):
            self.logger.info(f"Author: {author} | Base: {current_base}")
            return self._process_pull_request(
                pr,
                number,
                author,
                current_base,
                dry_run=dry_run,
                require_ci=require_ci,
            )

    def _process_pull_request(
        self,
        pr: dict,
        number: int,
        author: str,
        current_base: str,
        *,
        dry_run: bool,
        require_ci: bool,
    ) -> bool:
        username = self._resolve_student_login(author)
        if not username:
            return False
        if not self.route_base(number, current_base, username):
            return False
        week = self.submission_week(pr)
        if not week:
            self.logger.warning(f"Could not detect exercise week for PR #{number}; skipping.")
            return False
        self.logger.info(f"Detected submission week: {week}")

        if self._actions_pending(pr):
            self.logger.warning(
                f"Actions are still running for PR #{number}; leaving it for a later review."
            )
            return False
        if not self._verify_submission(
            pr, number, week, username, require_ci=require_ci, dry_run=dry_run
        ):
            return False
        if dry_run:
            self.logger.info(f"[Dry Run] Would approve, comment, and squash merge PR #{number}.")
            return True
        return self._review_and_merge(number, week, username)

    def _resolve_student_login(self, author: str) -> str | None:
        if not author:
            self.logger.error("Could not resolve PR author.")
            return None
        try:
            return StudentIdentity.validate(author)
        except ValueError as error:
            self.logger.error(f"Invalid student login: {error}")
            return None

    def _verify_submission(
        self,
        pr: dict,
        number: int,
        week: str,
        username: str,
        *,
        require_ci: bool,
        dry_run: bool,
    ) -> bool:
        status = self.ci_status(pr)
        if status is True:
            self.logger.success("Grading and Actions checks passed.")
            return True
        if status is False:
            failed = [
                check.get("name") or check.get("workflowName") or "GitHub Actions check"
            for check in latest_status_checks(pr.get("statusCheckRollup") or [])
                if (check.get("conclusion") or "").upper() in {
                    "FAILURE", "TIMED_OUT", "STARTUP_FAILURE", "CANCELLED", "ACTION_REQUIRED"
                }
            ]
            details = ", ".join(failed) or f"Grading did not pass for `{week}`."
            self.logger.error(f"Failed checks: {details}")
            if not dry_run:
                self._request_attention(number, username, week)
            return False
        if require_ci:
            self.logger.warning(f"No successful Grading check is available for PR #{number}.")
            if not dry_run:
                self._request_attention(number, username, week)
            return False

        passed, details = self.verifier.verify(number, week)
        if not passed:
            self.logger.error(f"Tests failed for {week}:")
            self.logger.error("\n".join(details.splitlines()[-10:]))
            if not dry_run:
                self._request_attention(number, username, week)
            return False
        self.logger.success("Local test suite passed.")
        return True

    def _request_attention(self, number: int, username: str, week: str) -> None:
        self._github_action(
            lambda: self.api.assign_pull_request(self.repository, number, [username])
        )
        self._github_action(lambda: self.api.comment_on_pull_request(
            self.repository,
            number,
            f"Automated grading or an Actions check did not pass for `{week}`. "
            "Please review the failed checks, fix the exercise, and push an update. "
            "This submission will remain open until grading passes.",
        ))

    def _review_and_merge(self, number: int, week: str, username: str) -> bool:
        review_message = f"Reviewed: All automated tests for `{week}` passed successfully. Well done!"
        self.approve(number, review_message)
        self.comment_on(number)
        if not self.squash_merge(number):
            self.logger.error(f"Failed to squash merge PR #{number}.")
            return False
        self.logger.success(f"Successfully squashed and merged PR #{number} into '{username}'!")
        return True

    def process_many(
        self,
        pull_requests: list[dict],
        *,
        dry_run: bool = False,
        require_ci: bool = False,
    ) -> int:
        if not pull_requests:
            self.logger.info(f"No open pull requests found in {self.repository}.")
            return 0
        self.logger.info(f"Found {len(pull_requests)} open pull request(s) in {self.repository}.")
        successes = sum(
            self.process(pr, dry_run=dry_run, require_ci=require_ci)
            for pr in pull_requests
        )
        failures = len(pull_requests) - successes
        with self.logger.group("Summary"):
            self.logger.success(f"Merged / Verified: {successes}")
            if failures:
                self.logger.warning(f"Failed / Skipped: {failures}")
        return int(failures > 0)


