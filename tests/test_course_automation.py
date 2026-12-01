"""Verify class-based fork synchronization and student PR routing."""

from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from test_sync_course import git, publish
from test_sync_course import repos as shared_repos

from scripts.core.application.logging import LoggerPort
from scripts.core.application.services.course_automation import (
    CourseAutomationService,
    StudentBranchManager,
    SubmissionRouter,
)
from scripts.core.application.services.course_sync import CourseSyncService
from scripts.core.integrations.git.branch_synchronizer import ForkBranchSynchronizer
from scripts.core.integrations.git.course_sync_repository import CourseSyncRepository
from scripts.core.integrations.git.repository import GitCommandRunner, StudentWorkspace
from scripts.core.integrations.github.ports import GitHubRequestError
from scripts.course_automation import load_pull_request_event


def test_course_automation_uses_the_registered_logger_port(monkeypatch):
    from scripts import course_automation

    requests = []

    class Container:
        def get(self, service):
            requests.append(service)
            if service is LoggerPort:
                return SimpleNamespace(error=lambda _message: None, info=lambda _message: None)
            if service is course_automation.GitHubAuthenticationGuard:
                return SimpleNamespace(require=lambda _message: None)
            if service is CourseAutomationService:
                return SimpleNamespace(synchronize=lambda _repository: [])
            raise AssertionError(f"Unexpected service requested: {service}")

    @contextmanager
    def fake_setup_container(*_args, **_kwargs):
        yield Container()

    monkeypatch.setattr(course_automation, "setup_container", fake_setup_container)
    monkeypatch.setattr("sys.argv", ["course_automation.py"])
    monkeypatch.delenv("GITHUB_EVENT_NAME", raising=False)

    assert course_automation.main() == 0
    assert LoggerPort in requests


@pytest.fixture
def repos(tmp_path, monkeypatch):
    return shared_repos.__wrapped__(tmp_path, monkeypatch)


def test_fork_sync_preserves_answers_and_updates_both_branches(repos, tmp_path):
    course, student, fork = repos
    git(student, "fetch", "--unshallow", str(course))
    git(student, "checkout", "-b", "workspace")
    answer = student / "exercises/week_01/practice.py"
    answer.write_text("print(42)\n")
    git(student, "add", ".")
    git(student, "commit", "-m", "Student answers")
    saved = git(student, "rev-parse", "HEAD")
    git(student, "push", "origin", "main", "workspace")
    publish(course)
    synchronizer = ForkBranchSynchronizer()
    synchronizer.synchronize(tmp_path / "runner", str(course), str(fork))
    assert git(fork, "show", "workspace:exercises/week_01/practice.py") == "print(42)"
    for branch in ("main", "workspace"):
        assert git(fork, "show", f"{branch}:exercises/week_02/challenge.py") == "# Week 02"
    git(fork, "merge-base", "--is-ancestor", saved, "workspace")
    head = git(fork, "rev-parse", "workspace")
    synchronizer.synchronize(tmp_path / "second", str(course), str(fork))
    assert git(fork, "rev-parse", "workspace") == head
    answer.write_text("print(43)\n")
    git_runner = GitCommandRunner()
    CourseSyncService(
        workspace=StudentWorkspace(git_runner), repository=CourseSyncRepository(git_runner),
        scheduled_sync_installer=NoScheduledSyncInstaller(),
        upstream_url=str(course), output=lambda _message: None,
    ).synchronize(student)
    assert git(fork, "show", "workspace:exercises/week_01/practice.py") == "print(43)"
    git(fork, "merge-base", "--is-ancestor", head, "workspace")


class NoScheduledSyncInstaller:
    def enable(self, _repo_dir):
        return None


def test_fork_without_workspace_gets_one(repos, tmp_path):
    course, student, fork = repos
    git(student, "fetch", "--unshallow", str(course))
    git(student, "push", "origin", "main")
    publish(course)
    ForkBranchSynchronizer().synchronize(tmp_path / "runner", str(course), str(fork))
    assert git(fork, "rev-parse", "main") == git(fork, "rev-parse", "workspace")


class FakeGitHub:
    def __init__(self):
        self.refs = {"main": "course-sha"}
        self.calls = []

    def request(self, path, method="GET", data=None):
        self.calls.append((path, method, data))
        if "/git/ref/heads/" in path:
            branch = path.rsplit("/", 1)[1]
            if branch not in self.refs:
                raise GitHubRequestError(404, "Not Found")
            return {"object": {"sha": self.refs[branch]}}
        if path.endswith("/git/refs"):
            self.refs[data["ref"].removeprefix("refs/heads/")] = data["sha"]
            return {}
        if path == "repos/ada/course":
            return {"parent": {"full_name": "teacher/course"}}
        if "/pulls/" in path or path.endswith("/dispatches"):
            return {}
        raise AssertionError(path)

    def branch_reference(self, repository, branch):
        return self.request(f"repos/{repository}/git/ref/heads/{branch}")

    def create_branch(self, repository, branch, sha):
        return self.request(f"repos/{repository}/git/refs", "POST", {
            "ref": f"refs/heads/{branch}", "sha": sha,
        })

    def repository(self, name):
        return self.request(f"repos/{name}")

    def update_pull_request_base(self, repository, number, base):
        return self.request(f"repos/{repository}/pulls/{number}", "PATCH", {"base": base})

    def dispatch_workflow(self, repository, workflow, ref, inputs):
        return self.request(
            f"repos/{repository}/actions/workflows/{workflow}/dispatches", "POST",
            {"ref": ref, "inputs": inputs},
        )

    def branches(self, _repository):
        return []

    def list_forks(self, repository):
        return list(self.pages(f"repos/{repository}/forks"))

    def open_pull_requests(self, repository, limit=200):
        return list(self.pages(f"repos/{repository}/pulls?state=open"))[:limit]

    def open_pull_requests_for_routing(self, repository):
        return list(self.pages(f"repos/{repository}/pulls?state=open"))


def test_student_branch_is_created_once_and_never_reset():
    api = FakeGitHub()
    branches = StudentBranchManager(api)
    branches.ensure("teacher/course", "ada")
    assert api.refs["ada"] == "course-sha"
    api.refs["ada"] = "instructor-merged-work"
    api.refs["main"] = "new-course-sha"
    branches.ensure("teacher/course", "ada")
    assert api.refs["ada"] == "instructor-merged-work"


def submission():
    return {
        "number": 3, "user": {"login": "ada"}, "base": {"ref": "main"},
        "head": {"ref": "submit/week_01_intro", "repo": {
            "fork": True, "full_name": "ada/course", "owner": {"login": "ada"},
        }},
    }


def test_existing_main_pr_is_routed_to_username_branch():
    api = FakeGitHub()
    assert SubmissionRouter(api, "teacher/course").route(submission())
    assert ("repos/teacher/course/pulls/3", "PATCH", {"base": "ada"}) in api.calls
    assert not any(path.endswith("/dispatches") for path, _method, _data in api.calls)


def test_unrelated_author_cannot_route_another_students_pr():
    api = FakeGitHub()
    pr = submission()
    pr["user"]["login"] = "someone-else"
    assert not SubmissionRouter(api, "teacher/course").route(pr)
    assert api.calls == []


def test_open_submission_routing_uses_full_pull_request_records():
    class API(FakeGitHub):
        def open_pull_requests(self, _repository, _limit=200):
            pytest.fail("Compact CLI pull request records lack routing metadata")

        def open_pull_requests_for_routing(self, _repository):
            return [submission()]

    api = API()
    service = CourseAutomationService(
        api,
        course="teacher/course",
        synchronizer=SimpleNamespace(),
    )

    assert service._route_open_submissions() == []
    assert ("repos/teacher/course/pulls/3", "PATCH", {"base": "ada"}) in api.calls


@pytest.mark.parametrize("login", ["main", "workspace", "../main", "name/branch"])
def test_invalid_student_branches_are_rejected(login):
    with pytest.raises(ValueError):
        StudentBranchManager(FakeGitHub()).ensure("teacher/course", login)


@pytest.mark.parametrize("permissions", [None, {}, {"push": False}])
def test_fork_uses_its_own_token_without_user_permission_flags(permissions):
    class InstallationAPI:
        def request(self, path, method="GET", data=None):
            assert path == "repos/ada/course"
            metadata = {"full_name": "ada/course", "parent": {"full_name": "teacher/course"}}
            if permissions is not None:
                metadata["permissions"] = permissions
            return metadata

        def repository(self, name):
            return self.request(f"repos/{name}")

        def actions_permissions(self, _repository, enabled=None):
            return {"enabled": bool(enabled)}

        def enable_workflow(self, *_args):
            return {}

    class Synchronizer:
        def __init__(self):
            self.calls = []

        def synchronize(self, *args):
            self.calls.append(args)

    sync = Synchronizer()
    service = CourseAutomationService(
        InstallationAPI(), course="teacher/course", synchronizer=sync
    )
    result = service.synchronize("ada/course")
    assert len(sync.calls) == 1
    assert result == [("ada/course", "main and workspace synchronized")]


def test_real_push_errors_still_fail_the_fork_sync():
    class API:
        def request(self, path):
            return {"full_name": "ada/course", "parent": {"full_name": "teacher/course"}}

        def repository(self, name):
            return self.request(f"repos/{name}")

    class RejectingSynchronizer:
        def synchronize(self, *args):
            raise RuntimeError("Git push rejected: write access not granted")

    service = CourseAutomationService(
        API(), course="teacher/course", synchronizer=RejectingSynchronizer()
    )
    result = service.synchronize("ada/course")
    assert result[0][1].startswith("FAILED: Git push rejected")


def test_course_provisions_branches_without_student_fork_secrets():
    class API(FakeGitHub):
        def pages(self, path):
            if path == "repos/teacher/course/forks":
                return iter([{"full_name": "ada/course", "owner": {"login": "ada"}}])
            assert path == "repos/teacher/course/pulls?state=open"
            return iter([])

    api = API()
    class NeverSync:
        def synchronize(self, *args):
            pytest.fail("Course token cannot write student forks")

    service = CourseAutomationService(api, course="teacher/course", synchronizer=NeverSync())
    result = service.synchronize("teacher/course")
    assert api.refs["ada"] == "course-sha"
    assert result[0][1].startswith("BLOCKED: COURSE_SYNC_TOKEN is required")


def test_pull_request_event_preflight_checks_target_before_reading_event(monkeypatch):
    monkeypatch.delenv("GITHUB_EVENT_PATH", raising=False)

    with pytest.raises(RuntimeError, match="only in the course repository"):
        load_pull_request_event("student/course")


def test_pull_request_event_preflight_requires_payload_file(monkeypatch):
    from scripts.core.application.preflight import EnvironmentPreflightError

    monkeypatch.delenv("GITHUB_EVENT_PATH", raising=False)

    with pytest.raises(EnvironmentPreflightError, match="GITHUB_EVENT_PATH"):
        load_pull_request_event("Krr0ptioN/acu-cse-101-pract-ce")


def test_pull_request_event_preflight_loads_pull_request_metadata(tmp_path, monkeypatch):
    event_path = tmp_path / "event.json"
    event_path.write_text('{"pull_request": {"number": 7}}')
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))

    assert load_pull_request_event("krr0ption/acu-cse-101-pract-ce") == {"number": 7}
