"""Repository pattern translating course operations into GitHub commands."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from wireup import Inject, injectable

from .commands import (
    ActionsPermissionsCommand,
    ApiRequestCommand,
    BranchReferenceCommand,
    CreateBranchCommand,
    CreatePullRequestCommand,
    DispatchWorkflowCommand,
    EnableWorkflowCommand,
    ListBranchesCommand,
    ListForksCommand,
    MergePullRequestCommand,
    OpenPullRequestsCommand,
    OpenSubmissionPullRequestsCommand,
    PullRequestCommand,
    PullRequestCommentCommand,
    PullRequestFileCommand,
    PullRequestReviewCommand,
    RepositoryFromRemoteCommand,
    RepositoryMetadataCommand,
    UpdatePullRequestBaseCommand,
)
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

    def execute(self, command):
        return self.runner.execute(command)

    def request(self, path: str, method: str = "GET", data=None):
        return self.execute(ApiRequestCommand(path, method, data))

    def pages(self, path: str):
        return self.runner.pages(path)

    def repository(self, name: str):
        return self.execute(RepositoryMetadataCommand(name))

    def repository_for_remote(self, remote: str):
        return self.execute(RepositoryFromRemoteCommand(remote))

    def branches(self, repository: str):
        return self.execute(ListBranchesCommand(repository))

    def branch_exists(self, repository: str, branch: str) -> bool:
        try:
            self.branch_reference(repository, branch)
            return True
        except GitHubRequestError as error:
            if error.status_code == 404:
                return False
            raise

    def open_submission_pull_requests(self, repository: str, head: str):
        return self.execute(OpenSubmissionPullRequestsCommand(repository, head))

    def create_pull_request(self, repository: str, title: str, head: str, base: str, body: str):
        return self.execute(CreatePullRequestCommand(repository, title, head, base, body))

    def list_forks(self, repository: str):
        return self.execute(ListForksCommand(repository))

    def pull_request(self, repository: str, number: int):
        return self.execute(PullRequestCommand(repository, number))

    def pull_request_file(self, repository: str, number: int, path: str):
        return self.execute(PullRequestFileCommand(repository, number, path))

    def open_pull_requests(self, repository: str, limit: int = 200):
        return self.execute(OpenPullRequestsCommand(repository, limit))

    def branch_reference(self, repository: str, branch: str):
        return self.execute(BranchReferenceCommand(repository, branch))

    def create_branch(self, repository: str, branch: str, sha: str):
        return self.execute(CreateBranchCommand(repository, branch, sha))

    def update_pull_request_base(self, repository: str, number: int, base: str):
        return self.execute(UpdatePullRequestBaseCommand(repository, number, base))

    def dispatch_workflow(self, repository: str, workflow: str, ref: str, inputs: dict[str, str]):
        return self.execute(DispatchWorkflowCommand(repository, workflow, ref, inputs))

    def actions_permissions(self, repository: str, enabled: bool | None = None):
        return self.execute(ActionsPermissionsCommand(repository, enabled))

    def enable_workflow(self, repository: str, workflow: str):
        return self.execute(EnableWorkflowCommand(repository, workflow))

    def approve_pull_request(self, repository: str, number: int, message: str):
        return self.execute(PullRequestReviewCommand(repository, number, message))

    def comment_on_pull_request(self, repository: str, number: int, message: str):
        return self.execute(PullRequestCommentCommand(repository, number, message))

    def merge_pull_request(self, repository: str, number: int, method: str = "squash"):
        return self.execute(MergePullRequestCommand(repository, number, method))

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
