"""Commands encapsulate one GitHub operation and its request data."""

from __future__ import annotations

import json
import urllib.parse
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .runner import GitHubRunner


class GitHubCommand(ABC):
    """Command pattern contract; commands contain intent, the runner owns I/O."""

    @abstractmethod
    def execute(self, runner: GitHubRunner) -> Any:
        """Execute this operation through the injected GitHub runner."""


@dataclass(frozen=True)
class ApiRequestCommand(GitHubCommand):
    path: str
    method: str = "GET"
    data: Any = None

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(self.path, method=self.method, data=self.data)


@dataclass(frozen=True)
class RepositoryMetadataCommand(GitHubCommand):
    repository: str

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(f"repos/{self.repository}")


@dataclass(frozen=True)
class RepositoryFromRemoteCommand(GitHubCommand):
    remote: str

    def execute(self, runner: GitHubRunner) -> Any:
        result = runner.run_cli([
            "repo", "view", self.remote,
            "--json", "nameWithOwner,owner,parent,isFork",
        ])
        return json.loads(result)


@dataclass(frozen=True)
class ListBranchesCommand(GitHubCommand):
    repository: str

    def execute(self, runner: GitHubRunner) -> Any:
        return list(runner.pages(f"repos/{self.repository}/branches"))


@dataclass(frozen=True)
class OpenSubmissionPullRequestsCommand(GitHubCommand):
    repository: str
    head: str

    def execute(self, runner: GitHubRunner) -> Any:
        query = urllib.parse.urlencode({"state": "open", "head": self.head})
        return runner.request(f"repos/{self.repository}/pulls?{query}")


@dataclass(frozen=True)
class CreatePullRequestCommand(GitHubCommand):
    repository: str
    title: str
    head: str
    base: str
    body: str

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(
            f"repos/{self.repository}/pulls", "POST",
            {"title": self.title, "head": self.head, "base": self.base, "body": self.body},
        )


@dataclass(frozen=True)
class ListForksCommand(GitHubCommand):
    repository: str

    def execute(self, runner: GitHubRunner) -> Any:
        return list(runner.pages(f"repos/{self.repository}/forks"))


@dataclass(frozen=True)
class PullRequestCommand(GitHubCommand):
    repository: str
    number: int

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(f"repos/{self.repository}/pulls/{self.number}")


@dataclass(frozen=True)
class PullRequestFileCommand(GitHubCommand):
    repository: str
    number: int
    path: str

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.pull_request_file(self.repository, self.number, self.path)


@dataclass(frozen=True)
class OpenPullRequestsCommand(GitHubCommand):
    repository: str
    limit: int = 200

    def execute(self, runner: GitHubRunner) -> Any:
        arguments = [
            "pr", "list", "-R", self.repository, "--state", "open",
            "--limit", str(self.limit), "--json",
            "number,title,author,headRefName,baseRefName,files,statusCheckRollup,mergeable",
        ]
        try:
            output = runner.run_cli(arguments)
            if output:
                return json.loads(output)
        except (OSError, RuntimeError):
            pass
        return list(runner.pages(f"repos/{self.repository}/pulls?state=open"))[:self.limit]


@dataclass(frozen=True)
class BranchReferenceCommand(GitHubCommand):
    repository: str
    branch: str

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(f"repos/{self.repository}/git/ref/heads/{self.branch}")


@dataclass(frozen=True)
class CreateBranchCommand(GitHubCommand):
    repository: str
    branch: str
    sha: str

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(
            f"repos/{self.repository}/git/refs", "POST",
            {"ref": f"refs/heads/{self.branch}", "sha": self.sha},
        )


@dataclass(frozen=True)
class UpdatePullRequestBaseCommand(GitHubCommand):
    repository: str
    number: int
    base: str

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(
            f"repos/{self.repository}/pulls/{self.number}", "PATCH", {"base": self.base}
        )


@dataclass(frozen=True)
class DispatchWorkflowCommand(GitHubCommand):
    repository: str
    workflow: str
    ref: str
    inputs: dict[str, str]

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(
            f"repos/{self.repository}/actions/workflows/{self.workflow}/dispatches", "POST",
            {"ref": self.ref, "inputs": self.inputs},
        )


@dataclass(frozen=True)
class ActionsPermissionsCommand(GitHubCommand):
    repository: str
    enabled: bool | None = None

    def execute(self, runner: GitHubRunner) -> Any:
        path = f"repos/{self.repository}/actions/permissions"
        if self.enabled is None:
            return runner.request(path)
        return runner.request(path, "PUT", {"enabled": self.enabled})


@dataclass(frozen=True)
class EnableWorkflowCommand(GitHubCommand):
    repository: str
    workflow: str

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(
            f"repos/{self.repository}/actions/workflows/{self.workflow}/enable", "PUT"
        )


@dataclass(frozen=True)
class PullRequestReviewCommand(GitHubCommand):
    repository: str
    number: int
    message: str

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(
            f"repos/{self.repository}/pulls/{self.number}/reviews", "POST",
            {"event": "APPROVE", "body": self.message},
        )


@dataclass(frozen=True)
class PullRequestCommentCommand(GitHubCommand):
    repository: str
    number: int
    message: str

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(
            f"repos/{self.repository}/issues/{self.number}/comments", "POST",
            {"body": self.message},
        )


@dataclass(frozen=True)
class MergePullRequestCommand(GitHubCommand):
    repository: str
    number: int
    method: str = "squash"

    def execute(self, runner: GitHubRunner) -> Any:
        return runner.request(
            f"repos/{self.repository}/pulls/{self.number}/merge", "PUT",
            {"merge_method": self.method},
        )
