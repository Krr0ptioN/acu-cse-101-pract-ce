"""Application-facing GitHub operations backed by the shared transport runner."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode

from wireup import Inject, injectable

from .ports import (
    CourseAutomationRepositoryPort,
    ForkWorkflowRepositoryPort,
    GitHubAuthenticationPort,
    GitHubRequestError,
    GradingRepositoryPort,
    PullRequestFilesRepositoryPort,
    PullRequestReviewRepositoryPort,
    SubmissionCatalogRepositoryPort,
    SubmissionRepositoryPort,
)
from .runner import GitHubRunner


@injectable
class GitHubRepository:
    """Application-facing GitHub repository; all external I/O uses one runner."""

    def __init__(self, runner: GitHubRunner):
        self.runner = runner

    def request(self, path: str, method: str = "GET", data=None):
        return self.runner.request(path, method=method, data=data)

    def pages(self, path: str):
        return self.runner.pages(path)

    def repository(self, name: str):
        return self.runner.request(f"repos/{name}")

    def repository_for_remote(self, remote: str):
        output = self.runner.run_cli([
            "repo", "view", remote,
            "--json", "nameWithOwner,owner,parent,isFork",
        ])
        return json.loads(output)

    def branches(self, repository: str):
        return list(self.runner.pages(f"repos/{repository}/branches"))

    def branch_exists(self, repository: str, branch: str) -> bool:
        try:
            self.branch_reference(repository, branch)
            return True
        except GitHubRequestError as error:
            if error.status_code == 404:
                return False
            raise

    def open_submission_pull_requests(self, repository: str, head: str):
        query = urlencode({"state": "open", "head": head})
        return self.runner.request(f"repos/{repository}/pulls?{query}")

    def create_pull_request(self, repository: str, title: str, head: str, base: str, body: str):
        return self.runner.request(
            f"repos/{repository}/pulls", "POST",
            {"title": title, "head": head, "base": base, "body": body},
        )

    def list_forks(self, repository: str):
        return list(self.runner.pages(f"repos/{repository}/forks"))

    def pull_request(self, repository: str, number: int):
        return self.runner.request(f"repos/{repository}/pulls/{number}")

    def pull_request_file(self, repository: str, number: int, path: str):
        return self.runner.pull_request_file(repository, number, path)

    def open_pull_requests(self, repository: str, limit: int = 200):
        arguments = [
            "pr", "list", "-R", repository, "--state", "open",
            "--limit", str(limit), "--json",
            "number,title,author,headRefName,baseRefName,files,statusCheckRollup,mergeable",
        ]
        try:
            output = self.runner.run_cli(arguments)
            if output:
                return json.loads(output)
        except (OSError, RuntimeError):
            pass
        return list(self.runner.pages(f"repos/{repository}/pulls?state=open"))[:limit]

    def open_pull_requests_for_routing(self, repository: str):
        """Return full REST PR records required by submission routing."""
        return list(self.runner.pages(f"repos/{repository}/pulls?state=open"))

    def branch_reference(self, repository: str, branch: str):
        return self.runner.request(f"repos/{repository}/git/ref/heads/{branch}")

    def create_branch(self, repository: str, branch: str, sha: str):
        return self.runner.request(
            f"repos/{repository}/git/refs", "POST",
            {"ref": f"refs/heads/{branch}", "sha": sha},
        )

    def merge_branch(self, repository: str, base: str, head: str):
        return self.runner.request(
            f"repos/{repository}/merges", "POST", {"base": base, "head": head}
        )

    def dispatch_workflow(
        self, repository: str, workflow: str, ref: str, inputs: dict[str, str]
    ):
        return self.runner.request(
            f"repos/{repository}/actions/workflows/{workflow}/dispatches", "POST",
            {"ref": ref, "inputs": inputs},
        )

    def update_pull_request_base(self, repository: str, number: int, base: str):
        return self.runner.request(
            f"repos/{repository}/pulls/{number}", "PATCH", {"base": base}
        )

    def assign_pull_request(self, repository: str, number: int, assignees: list[str]):
        return self.runner.request(
            f"repos/{repository}/issues/{number}/assignees", "POST",
            {"assignees": assignees},
        )

    def actions_permissions(self, repository: str, enabled: bool | None = None):
        path = f"repos/{repository}/actions/permissions"
        if enabled is None:
            return self.runner.request(path)
        return self.runner.request(path, "PUT", {"enabled": enabled})

    def enable_workflow(self, repository: str, workflow: str):
        return self.runner.request(
            f"repos/{repository}/actions/workflows/{workflow}/enable", "PUT"
        )

    def approve_pull_request(self, repository: str, number: int, message: str):
        return self.runner.request(
            f"repos/{repository}/pulls/{number}/reviews", "POST",
            {"event": "APPROVE", "body": message},
        )

    def comment_on_pull_request(self, repository: str, number: int, message: str):
        return self.runner.request(
            f"repos/{repository}/issues/{number}/comments", "POST", {"body": message}
        )

    def merge_pull_request(self, repository: str, number: int, method: str = "squash"):
        return self.runner.request(
            f"repos/{repository}/pulls/{number}/merge", "PUT", {"merge_method": method}
        )

    def auth_token(self) -> str | None:
        return self.runner.auth_token()

    def run(self, arguments: list[str], body: str | None = None) -> str:
        return self.runner.run_cli(arguments, body=body)

    def configure_git(self, username: str) -> None:
        self.runner.configure_git(username)


@injectable
def provide_course_automation_repository(
    repository: GitHubRepository,
) -> CourseAutomationRepositoryPort:
    return repository


@injectable
def provide_fork_workflow_repository(
    repository: GitHubRepository,
) -> ForkWorkflowRepositoryPort:
    return repository


@injectable
def provide_grading_repository(repository: GitHubRepository) -> GradingRepositoryPort:
    return repository


@injectable
def provide_review_repository(
    repository: GitHubRepository,
) -> PullRequestReviewRepositoryPort:
    return repository


@injectable
def provide_pull_request_files_repository(
    repository: GitHubRepository,
) -> PullRequestFilesRepositoryPort:
    return repository


@injectable
def provide_submission_catalog_repository(
    repository: GitHubRepository,
) -> SubmissionCatalogRepositoryPort:
    return repository


@injectable
def provide_submission_repository(
    repository: GitHubRepository,
) -> SubmissionRepositoryPort:
    return repository


@injectable
def provide_github_authentication_port(
    repository: GitHubRepository,
) -> GitHubAuthenticationPort:
    return repository


@injectable(qualifier="fork")
def provide_fork_course_automation_repository(
    repo_dir: Annotated[Path, Inject(config="repo_dir")],
    token: Annotated[str | None, Inject(config="course_sync_token")],
) -> CourseAutomationRepositoryPort | None:
    if not token:
        return None
    return GitHubRepository(GitHubRunner(repo_dir, token=token))
