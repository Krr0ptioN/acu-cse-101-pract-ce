"""Course-side branch provisioning and submission routing services."""

from __future__ import annotations

import tempfile
from typing import Annotated

from wireup import Inject, injectable

from ...application.config import COURSE_REPOSITORY
from ...domain.identity import StudentIdentity
from ...integrations.git.ports import ForkBranchSyncPort
from ...integrations.github.ports import (
    CourseAutomationRepositoryPort,
    GitHubRequestError,
    StudentBranchRepositoryPort,
)
from ...integrations.github.repository_metadata import GitHubRepositoryMetadata


class StudentBranchManager:
    """Provision a student's course branch once without moving existing work."""

    def __init__(self, api: StudentBranchRepositoryPort):
        self.api = api

    def ensure(self, course: str, login: str) -> str:
        login = StudentIdentity.validate(login)
        try:
            return self.api.branch_reference(course, login)["object"]["sha"]
        except GitHubRequestError as error:
            if error.status_code != 404:
                raise
        sha = self.api.branch_reference(course, "main")["object"]["sha"]
        try:
            self.api.create_branch(course, login, sha)
        except GitHubRequestError as error:
            if error.status_code != 422:
                raise
            return self.api.branch_reference(course, login)["object"]["sha"]
        return sha


class SubmissionRouter:
    """Validate and route student submissions to retained student branches."""

    def __init__(self, api: CourseAutomationRepositoryPort, course: str = COURSE_REPOSITORY,
                 branches: StudentBranchManager | None = None):
        self.api = api
        self.course = course
        self.branches = branches or StudentBranchManager(api)

    def route(self, pr: dict) -> bool:
        head_repo = pr["head"].get("repo")
        if (
            not head_repo
            or not GitHubRepositoryMetadata(head_repo).is_fork
            or not pr["head"]["ref"].startswith("submit/")
        ):
            return False
        login = StudentIdentity.validate(head_repo["owner"]["login"])
        if pr["user"]["login"].lower() != login.lower():
            return False
        fork = self.api.repository(head_repo["full_name"])
        if not GitHubRepositoryMetadata(fork).has_parent(self.course):
            return False
        self.branches.ensure(self.course, login)
        if pr["base"]["ref"] != login:
            self.api.update_pull_request_base(self.course, pr["number"], login)
        return True


@injectable
class CourseAutomationService:
    """Coordinate repository synchronization, branch setup, and PR routing."""

    def __init__(
        self,
        api: CourseAutomationRepositoryPort,
        *,
        course: Annotated[str, Inject(config="course_repository")] = COURSE_REPOSITORY,
        fork_api: Annotated[
            CourseAutomationRepositoryPort | None, Inject(qualifier="fork")
        ] = None,
        branches_only: Annotated[bool, Inject(config="branches_only")] = False,
        synchronizer: ForkBranchSyncPort,
    ):
        self.api = api
        self.course = course
        self.fork_api = fork_api
        self.branches_only = branches_only
        self.synchronizer = synchronizer
        self.branches = StudentBranchManager(api)
        self.router = SubmissionRouter(api, course, self.branches)

    def synchronize(self, repository: str) -> list[tuple[str, str]]:
        central = repository.lower() == self.course.lower()
        forks = (
            self.api.list_forks(self.course)
            if central else [self.api.repository(repository)]
        )
        results = self._synchronize_forks(forks, central)
        if central:
            results.extend(self._synchronize_student_branches())
            results.extend(self._route_open_submissions())
        return results

    def _synchronize_student_branches(self) -> list[tuple[str, str]]:
        results = []
        try:
            branches = self.api.branches(self.course)
        except (GitHubRequestError, RuntimeError) as error:
            return [(self.course, f"FAILED: could not list student branches: {error}")]

        for branch in branches:
            name = branch.get("name", "")
            try:
                login = StudentIdentity.validate(name)
            except ValueError:
                continue
            try:
                self.api.merge_branch(self.course, login, "main")
                results.append((login, "student branch updated from main"))
            except (GitHubRequestError, RuntimeError) as error:
                results.append((login, f"FAILED: {error}"))
        return results

    def _synchronize_forks(
        self, forks: list[dict], central: bool
    ) -> list[tuple[str, str]]:
        results = []
        for fork in forks:
            results.append(self._synchronize_fork(fork, central))
        return results

    def _synchronize_fork(self, fork: dict, central: bool) -> tuple[str, str]:
        name = fork["full_name"]
        try:
            self._validate_fork(fork, central)
            self._ensure_student_branch(fork, central)
            if central:
                return self._dispatch_student_fork_sync(name)
            if self.branches_only:
                return name, "student branch ready; fork synchronization skipped by --branches-only"
            self._synchronize_fork_repository(name)
            return name, "main and workspace synchronized"
        except (GitHubRequestError, RuntimeError, ValueError) as error:
            return name, f"FAILED: {error}"

    def _dispatch_student_fork_sync(self, repository: str) -> tuple[str, str]:
        if self.branches_only:
            return repository, "student branch ready; fork synchronization skipped by --branches-only"
        if self.fork_api is None:
            return repository, "BLOCKED: COURSE_SYNC_TOKEN is required to dispatch fork synchronization"
        self.fork_api.dispatch_workflow(repository, "course-sync.yml", "main", {})
        return repository, "course sync workflow dispatched in student fork"

    def _validate_fork(self, fork: dict, central: bool) -> None:
        if not central and not GitHubRepositoryMetadata(fork).has_parent(self.course):
            raise ValueError("This repository is not a direct fork of the course repository.")

    def _ensure_student_branch(self, fork: dict, central: bool) -> None:
        if central:
            self.branches.ensure(self.course, fork["owner"]["login"])

    def _synchronize_fork_repository(self, name: str) -> None:
        with tempfile.TemporaryDirectory(prefix="course-fork-sync-") as directory:
            self.synchronizer.synchronize(
                directory, f"https://github.com/{self.course}.git",
                f"https://github.com/{name}.git",
            )

    def _route_open_submissions(self) -> list[tuple[str, str]]:
        results = []
        for pr in self.api.open_pull_requests_for_routing(self.course):
            try:
                self.router.route(pr)
            except (GitHubRequestError, ValueError) as error:
                results.append(("PR #" + str(pr["number"]), f"FAILED: {error}"))
        return results

    def route_event(self, repository: str, pull_request: dict) -> bool:
        """Handle trusted pull_request_target metadata routing."""
        if repository.lower() != self.course.lower():
            raise RuntimeError("Submission routing runs only in the course repository.")
        return self.router.route(pull_request)
