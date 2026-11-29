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
        comment: Annotated[str, Inject(config="review_comment")] = DEFAULT_COMMENT,
    ):
        self.repository = repository
        self.api = api
        self.verifier = verifier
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
        for check in pr.get("statusCheckRollup") or []:
            name = check.get("name") or check.get("workflowName") or ""
            conclusion = (check.get("conclusion") or "").upper()
            if "TA Automated Grading" in name or name == "grade":
                if conclusion == "SUCCESS":
                    return True
                if conclusion in ("FAILURE", "TIMED_OUT", "STARTUP_FAILURE"):
                    return False
        return None

    def route_base(self, number: int, current: str, expected: str) -> bool:
        if current.lower() == expected.lower():
            return True
        try:
            StudentBranchManager(self.api).ensure(self.repository, expected)
            self.api.update_pull_request_base(self.repository, number, expected)
            print(f"  Re-routed base branch from '{current}' to '{expected}'")
            return True
        except (GitHubRequestError, RuntimeError, ValueError) as error:
            print(f"  Failed to re-route base branch to '{expected}': {error}")
            return False

    def _github_action(self, action: Callable[[], object]) -> bool:
        try:
            action()
            return True
        except (GitHubRequestError, OSError, RuntimeError, ValueError) as error:
            print(f"  GitHub action failed: {error}")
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

    def process(self, pr: dict, *, dry_run: bool = False) -> bool:
        number = pr["number"]
        title = pr.get("title", "")
        author = pr.get("author", {}).get("login") or pr.get("user", {}).get("login", "")
        current_base = pr.get("baseRefName") or pr.get("base", {}).get("ref", "")
        print(f"\n{'-' * 60}\nProcessing PR #{number}: {title}")
        print(f"  Author: {author} | Base: {current_base}")
        username = self._resolve_student_login(author)
        if not username:
            return False
        if not self.route_base(number, current_base, username):
            return False
        week = self.submission_week(pr)
        if not week:
            print(f"  Could not detect exercise week for PR #{number}; skipping.")
            return False
        print(f"  Detected submission week: {week}")

        if not self._verify_submission(pr, number, week):
            return False
        if dry_run:
            print(f"  [Dry Run] Would approve, comment, and squash merge PR #{number}.")
            return True
        return self._review_and_merge(number, week, username)

    @staticmethod
    def _resolve_student_login(author: str) -> str | None:
        if not author:
            print("  Error: Could not resolve PR author.")
            return None
        try:
            return StudentIdentity.validate(author)
        except ValueError as error:
            print(f"  Invalid student login: {error}")
            return None

    def _verify_submission(self, pr: dict, number: int, week: str) -> bool:
        if self.ci_status(pr) is True:
            print("  CI Automated Grading passed.")
            return True
        passed, details = self.verifier.verify(number, week)
        if not passed:
            print(f"  Tests failed for {week}:")
            print("\n".join(details.splitlines()[-10:]))
            return False
        print("  Local test suite passed.")
        return True

    def _review_and_merge(self, number: int, week: str, username: str) -> bool:
        review_message = f"Reviewed: All automated tests for `{week}` passed successfully. Well done!"
        self.approve(number, review_message)
        self.comment_on(number)
        if not self.squash_merge(number):
            print(f"  Failed to squash merge PR #{number}.")
            return False
        print(f"  Successfully squashed and merged PR #{number} into '{username}'!")
        return True

    def process_many(self, pull_requests: list[dict], *, dry_run: bool = False) -> int:
        if not pull_requests:
            print(f"No open pull requests found in {self.repository}.")
            return 0
        print(f"Found {len(pull_requests)} open pull request(s) in {self.repository}.")
        successes = sum(self.process(pr, dry_run=dry_run) for pr in pull_requests)
        failures = len(pull_requests) - successes
        print(f"\n=== Summary ===\nMerged / Verified: {successes}")
        if failures:
            print(f"Failed / Skipped: {failures}")
        return int(failures > 0)


