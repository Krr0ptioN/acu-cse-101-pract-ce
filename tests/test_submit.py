"""Submission snapshots use injected GitHub and Git adapters."""

import json
import subprocess
from io import StringIO
from types import SimpleNamespace

import pytest
from rich.console import Console
from test_sync_course import git
from test_sync_course import repos as shared_repos

from scripts.core.application.config import COURSE_REPOSITORY
from scripts.core.application.services.submission import (
    ExerciseCatalog,
    InteractiveWeekSelection,
    SubmissionService,
    SubmissionWorkflow,
)
from scripts.core.integrations.console.logger import RichLogger
from scripts.core.integrations.git.repository import (
    GitCommandRunner,
    StudentWorkspace,
    WorkspaceLock,
)
from scripts.core.integrations.github.repository import GitHubRepository
from scripts.core.integrations.github.runner import GitHubRunner


def quiet_logger():
    console = Console(file=StringIO(), width=100)
    return RichLogger(console=console, error_console=console)


@pytest.fixture
def repos(tmp_path, monkeypatch):
    return shared_repos.__wrapped__(tmp_path, monkeypatch)


class FakeSubmissionGitHub:
    def __init__(self, owner="ada", fail=False):
        self.owner = owner
        self.fail = fail
        self.calls = []

    def configure_git(self, username):
        assert username == self.owner

    def run(self, args, body=None):
        self.calls.append(args)
        if self.fail:
            raise RuntimeError("API unavailable")
        if args[:2] == ["repo", "view"]:
            owner, name = COURSE_REPOSITORY.split("/")
            return json.dumps({
                "nameWithOwner": f"{self.owner}/course",
                "isFork": True,
                "owner": {"login": self.owner},
                "parent": {"owner": {"login": owner}, "name": name},
            })
        if args[:2] == ["pr", "create"]:
            return "https://github.com/teacher/course/pull/1"
        if "pulls" in args:
            return "[]"
        if args and args[0] == "api" and "branches" in args[1]:
            return "[]"
        return "{}"

    def repository_for_remote(self, _remote):
        if self.fail:
            raise RuntimeError("API unavailable")
        owner, name = COURSE_REPOSITORY.split("/")
        return {
            "nameWithOwner": f"{self.owner}/course", "isFork": True,
            "owner": {"login": self.owner},
            "parent": {"owner": {"login": owner}, "name": name},
        }

    def branches(self, _repository):
        return []

    def branch_exists(self, _repository, _branch):
        return True

    def open_submission_pull_requests(self, repository, head):
        self.calls.append(("open_submission_pull_requests", repository, head))
        return []

    def update_pull_request_base(self, repository, number, base):
        self.calls.append(("update_pull_request_base", repository, number, base))

    def create_pull_request(self, repository, title, head, base, body):
        self.calls.append(("create_pull_request", repository, title, head, base, body))
        return {"html_url": "https://github.com/teacher/course/pull/1"}


def local_git_runner(course):
    def run(command, **kwargs):
        command = [str(course) if arg == f"https://github.com/{COURSE_REPOSITORY}.git" else arg
                   for arg in command]
        return subprocess.run(command, check=kwargs.pop("check", False), **kwargs)
    return GitCommandRunner(run=run)


def test_submission_targets_username_and_only_includes_selected_week(repos):
    course, student, fork = repos
    git(student, "fetch", "--unshallow", str(course))
    git(course, "branch", "ada")
    git(student, "push", "origin", "main")
    git(student, "checkout", "-b", "workspace")
    (student / "exercises/week_01/practice.py").write_text("print(42)\n")
    other = student / "exercises/week_02"
    other.mkdir()
    (other / "practice.py").write_text("print('other work')\n")
    git_runner = local_git_runner(course)
    github = FakeSubmissionGitHub()
    service = SubmissionService(
        student, git=git_runner, github=github,
        workspace=StudentWorkspace(git_runner),
        lock_factory=WorkspaceLock,
        logger=quiet_logger(),
    )

    service.submit("week_01")

    creation = next(call for call in github.calls if call[0] == "create_pull_request")
    assert creation[1] == COURSE_REPOSITORY
    assert creation[3] == "ada:submit/week_01"
    assert creation[4] == "ada"
    assert git(student, "branch", "--show-current") == "workspace"
    assert git(fork, "show", "submit/week_01:exercises/week_01/practice.py") == "print(42)"
    assert "week_02" not in git(fork, "ls-tree", "--name-only", "submit/week_01:exercises")
    assert (student / "exercises/week_02/practice.py").is_file()


def test_failed_submission_does_not_create_pr_and_restores_workspace(repos):
    _course, student, _ = repos
    git(student, "checkout", "-b", "workspace")
    git_runner = GitCommandRunner()
    service = SubmissionService(
        student, git=git_runner, github=FakeSubmissionGitHub(fail=True),
        workspace=StudentWorkspace(git_runner),
        lock_factory=WorkspaceLock,
        logger=quiet_logger(),
    )
    with pytest.raises(RuntimeError, match="API unavailable"):
        service.submit("week_01")
    assert git(student, "branch", "--show-current") == "workspace"


def test_submission_authentication_guard_runs_before_challenge_tests(tmp_path):
    events = []

    class Guard:
        def require(self, _message):
            events.append("preflight")

    class TestRunner:
        def run(self, _repo_dir, _week):
            events.append("tests")
            return True

    class Service:
        def submit(self, _week):
            events.append("submit")

    workflow = SubmissionWorkflow(
        tmp_path, service=Service(), test_runner=TestRunner(), auth_guard=Guard()
    )

    assert workflow.run("week_01")
    assert events == ["preflight", "tests", "submit"]


def test_test_only_submission_skips_github_authentication(tmp_path):
    events = []

    class Guard:
        def require(self, _message):
            raise AssertionError("Test-only mode does not need GitHub authentication")

    class TestRunner:
        def run(self, _repo_dir, _week):
            events.append("tests")
            return True

    class Service:
        def submit(self, _week):
            raise AssertionError("Test-only mode does not submit")

    workflow = SubmissionWorkflow(
        tmp_path, service=Service(), test_runner=TestRunner(), auth_guard=Guard()
    )

    assert workflow.run("week_01", test_only=True)
    assert events == ["tests"]


def test_week_catalog_detects_file_and_modified_week(tmp_path):
    repo = tmp_path / "repo"
    (repo / "exercises/week_01_intro").mkdir(parents=True)
    (repo / "exercises/week_02_vars").mkdir(parents=True)
    git(repo, "init")
    git(repo, "config", "user.name", "Tester")
    git(repo, "config", "user.email", "tester@example.com")
    (repo / "exercises/week_01_intro/practice.py").write_text("print(1)\n")
    (repo / "exercises/week_02_vars/practice.py").write_text("print(2)\n")
    git(repo, "add", "exercises/")
    git(repo, "commit", "-m", "init")
    catalog = ExerciseCatalog(repo, GitCommandRunner(), FakeSubmissionGitHub())
    file_path = str(repo / "exercises/week_02_vars/practice.py")
    assert catalog.detect(file_path=file_path) == "week_02_vars"
    (repo / "exercises/week_02_vars/practice.py").write_text("print('updated')\n")
    assert catalog.detect() == "week_02_vars"


def test_interactive_week_strategy_lists_only_unsubmitted(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    (repo / "exercises/week_01_intro").mkdir(parents=True)
    (repo / "exercises/week_10_classes").mkdir()
    git(repo, "init")
    git(repo, "remote", "add", "origin", "https://github.com/ada/course.git")

    class GitHub:
        def run(self, args, body=None):
            if args[:2] == ["repo", "view"]:
                return '{"nameWithOwner":"ada/course"}'
            if "branches" in args[1]:
                return '[{"name":"main"},{"name":"submit/week_01_intro"}]'
            raise AssertionError(args)

        def repository_for_remote(self, _remote):
            return {"nameWithOwner": "ada/course"}

        def branches(self, _repository):
            return [{"name": "main"}, {"name": "submit/week_01_intro"}]

    catalog = ExerciseCatalog(repo, GitCommandRunner(), GitHub())
    prompts = []
    selection = InteractiveWeekSelection(
        input_fn=lambda prompt: prompts.append(prompt) or "1", output=lambda _text: None
    )
    assert selection.select(catalog) == "week_10_classes"
    assert prompts


def test_submission_client_falls_back_to_rest_when_cli_missing(monkeypatch, tmp_path):
    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return b'{"status":"ok"}'

    client = GitHubRepository(GitHubRunner(
        tmp_path, token="token", executable="gh",
        process_runner=lambda *args, **kwargs: SimpleNamespace(
            returncode=1, stdout="", stderr="authentication required"
        ),
        opener=lambda request, timeout: Response(),
    ))
    assert client.run(["api", "repos/test"]) == '{"status":"ok"}'


def test_submission_api_fallback_parses_method_before_path(tmp_path):
    class Response:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return b'[]'

    requests = []
    client = GitHubRepository(GitHubRunner(
        tmp_path, token="token", executable="gh",
        process_runner=lambda *args, **kwargs: SimpleNamespace(
            returncode=1, stdout="", stderr="authentication required"
        ),
        opener=lambda request, timeout: requests.append(request) or Response(),
    ))
    assert client.run([
        "api", "--method", "GET", "repos/test/pulls", "-f", "state=open"
    ]) == "[]"
    assert requests[0].get_method() == "GET"
    assert requests[0].full_url.endswith("/repos/test/pulls?state=open")
