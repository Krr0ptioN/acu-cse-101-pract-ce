"""The initial student sync installs and activates recurring fork updates."""

from types import SimpleNamespace

import pytest

from scripts.core.application.config import COURSE_REPOSITORY
from scripts.core.application.services.fork_workflow import ForkWorkflowInstaller


class FakeGit:
    def __init__(self, origin):
        self.origin = origin

    def checked(self, arguments, repo_dir):
        assert arguments == ["remote", "get-url", "origin"]
        return SimpleNamespace(stdout=self.origin + "\n")


class FakeGitHub:
    def __init__(self):
        self.calls = []

    def request(self, path, *args, data=None):
        self.calls.append((path, args, data))
        if path == "repos/ada/course":
            return {"parent": {"full_name": COURSE_REPOSITORY}}
        if path == "repos/ada/course/actions/permissions":
            return {"enabled": False}
        return {}

    def repository(self, name):
        return self.request(f"repos/{name}")

    def actions_permissions(self, repository, enabled=None):
        if enabled is None:
            return self.request(f"repos/{repository}/actions/permissions")
        return self.request(
            f"repos/{repository}/actions/permissions", "--method", "PUT",
            data={"enabled": enabled},
        )

    def enable_workflow(self, repository, workflow):
        return self.request(
            f"repos/{repository}/actions/workflows/{workflow}/enable", "--method", "PUT"
        )


class FakeSynchronizer:
    def __init__(self):
        self.calls = []

    def synchronize(self, *args):
        self.calls.append(args)


class Authenticated:
    def require(self, _message):
        return None


def test_initial_sync_updates_branches_then_enables_schedule(tmp_path):
    api = FakeGitHub()
    sync = FakeSynchronizer()
    installer = ForkWorkflowInstaller(
        tmp_path, api, git=FakeGit("https://github.com/ada/course.git"), synchronizer=sync,
        auth_guard=Authenticated(),
    )

    installer.install()

    assert sync.calls[0][1:] == (
        f"https://github.com/{COURSE_REPOSITORY}.git",
        "https://github.com/ada/course.git",
    )
    assert api.calls[-2] == (
        "repos/ada/course/actions/permissions", ("--method", "PUT"), {"enabled": True}
    )
    assert api.calls[-1] == (
        "repos/ada/course/actions/workflows/course-sync.yml/enable", ("--method", "PUT"), None
    )


def test_local_remotes_do_not_call_github_api(tmp_path):
    class NeverCallGitHub:
        def request(self, *args, **kwargs):
            raise AssertionError("Unexpected API call")

        def repository(self, *args, **kwargs):
            raise AssertionError("Unexpected API call")

    class UnusedSynchronizer:
        def synchronize(self, *_args):
            raise AssertionError("Unexpected synchronization")

    installer = ForkWorkflowInstaller(
        tmp_path, NeverCallGitHub(), git=FakeGit("/tmp/fork.git"),
        synchronizer=UnusedSynchronizer(), auth_guard=Authenticated(),
    )
    installer.install()


def test_fork_installation_requires_authentication_before_github_api(tmp_path):
    api = FakeGitHub()
    sync = FakeSynchronizer()

    class Unauthenticated:
        def require(self, message):
            raise RuntimeError(message)

    installer = ForkWorkflowInstaller(
        tmp_path, api, git=FakeGit("https://github.com/ada/course.git"),
        synchronizer=sync, auth_guard=Unauthenticated(),
    )

    with pytest.raises(RuntimeError, match="authentication is required"):
        installer.install()

    assert api.calls == []
    assert sync.calls == []
