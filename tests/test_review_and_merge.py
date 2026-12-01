"""Unit tests for pull-request review behavior."""

import base64
import json
from io import StringIO
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

from rich.console import Console

from scripts.core.application.services.review import PullRequestReviewService
from scripts.core.integrations.console.logger import RichLogger
from scripts.core.integrations.github.repository import GitHubRepository
from scripts.core.integrations.github.runner import GitHubRunner
from scripts.core.integrations.process.local_challenge_verifier import (
    LocalChallengeVerifier,
)


def service():
    return PullRequestReviewService(
        "teacher/course", api=FakeRepository(), verifier=FakeVerifier(),
        logger=quiet_logger(),
    )


def quiet_logger():
    console = Console(file=StringIO(), width=100)
    return RichLogger(console=console, error_console=console)


class FakeVerifier:
    def verify(self, *_args):
        return True, ""


class FakeRepository:
    def branch_reference(self, *_args):
        return {"object": {"sha": "a" * 40}}

    def create_branch(self, *_args):
        return {}

    def update_pull_request_base(self, *_args):
        return {}

    def approve_pull_request(self, *_args):
        return {}

    def comment_on_pull_request(self, *_args):
        return {}

    def merge_pull_request(self, *_args):
        return {}

    def pull_request(self, *_args):
        return {}


def test_detect_submission_week_from_head_ref():
    pr = {"headRefName": "submit/week_06_strings_lists_tuples_dicts"}
    assert service().submission_week(pr) == "week_06_strings_lists_tuples_dicts"


def test_detect_submission_week_from_files():
    pr = {
        "headRefName": "some-random-branch",
        "files": [{"path": "exercises/week_03_functions/challenge.py"}],
    }
    assert service().submission_week(pr) == "week_03_functions"


def test_detect_submission_week_none():
    pr = {"headRefName": "feature-branch", "files": [{"path": "README.md"}]}
    assert service().submission_week(pr) is None


def test_check_ci_status():
    assert service().ci_status({"statusCheckRollup": []}) is None
    assert service().ci_status({"statusCheckRollup": [{
        "workflowName": "Grading", "conclusion": "SUCCESS"
    }]}) is True
    assert service().ci_status({"statusCheckRollup": [{
        "name": "grade", "conclusion": "FAILURE"
    }]}) is False


def test_ci_status_uses_the_newest_result_for_repeated_checks():
    pr = {"statusCheckRollup": [
        {"name": "grade", "conclusion": "SUCCESS", "completedAt": "2026-12-01T04:16:35Z"},
        {"name": "grade", "conclusion": "FAILURE", "completedAt": "2026-11-30T21:51:01Z"},
    ]}

    assert service().ci_status(pr) is True


def test_pending_old_attempt_does_not_block_newer_completed_check():
    pr = {"statusCheckRollup": [
        {"name": "grade", "status": "COMPLETED", "conclusion": "SUCCESS", "completedAt": "2026-12-01T04:16:35Z"},
        {"name": "grade", "status": "IN_PROGRESS", "startedAt": "2026-11-30T21:50:00Z"},
    ]}

    assert service()._actions_pending(pr) is False


def test_route_pr_base_already_correct():
    class DummyAPI:
        pass

    reviewer = PullRequestReviewService(
        "test/repo", api=DummyAPI(), verifier=FakeVerifier(), logger=quiet_logger()
    )
    assert reviewer.route_base(1, "student1", "student1") is True


def test_processing_pull_request_groups_its_logs():
    output = StringIO()
    console = Console(file=output, width=100)
    logger = RichLogger(console=console, error_console=console)
    reviewer = PullRequestReviewService(
        "teacher/course", api=FakeRepository(), verifier=FakeVerifier(), logger=logger
    )

    assert reviewer.process({"number": 42, "title": "Week 3", "user": {"login": ""}}) is False

    assert "Processing PR #42: Week 3" in output.getvalue()
    assert "Could not resolve PR author." in output.getvalue()


def test_local_verifier_uses_trusted_test_and_files_from_the_pr(tmp_path):
    week = "week_03_functions"
    trusted_week = tmp_path / "exercises" / week
    trusted_week.mkdir(parents=True)
    (trusted_week / "test_challenge.py").write_text("# trusted test\n")
    (trusted_week / "challenge.py").write_text("# starter\n")

    class GitHubFiles:
        def __init__(self):
            self.requested = []

        def pull_request_file(self, _repository, _number, path):
            self.requested.append(path)
            return "# student answer\n" if path.endswith("challenge.py") else None

    github = GitHubFiles()

    def run_tests(_command, *, cwd, **_options):
        assert (cwd / "exercises" / week / "test_challenge.py").read_text() == "# trusted test\n"
        assert (cwd / "exercises" / week / "challenge.py").read_text() == "# student answer\n"
        return SimpleNamespace(returncode=0, stdout="passed", stderr="")

    verifier = LocalChallengeVerifier(tmp_path, "teacher/course", github, run_tests)
    assert verifier.verify(12, week) == (True, "passed")
    assert github.requested == [
        f"exercises/{week}/challenge.py",
        f"exercises/{week}/practice.py",
    ]


def test_github_repository_reads_pull_request_file_at_head_commit(tmp_path):
    commit = "a" * 40
    requests = []

    class Response:
        def __init__(self, payload):
            self.payload = json.dumps(payload).encode()

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return self.payload

    def open_request(request, timeout):
        requests.append((request, timeout))
        if "/pulls/12" in request.full_url:
            return Response({"head": {"sha": commit}})
        return Response({
            "encoding": "base64",
            "content": base64.b64encode(b"student code\n").decode(),
        })

    repository = GitHubRepository(
        GitHubRunner(tmp_path, token="token", executable="gh", opener=open_request)
    )

    assert repository.pull_request_file(
        "teacher/course", 12, "exercises/week_03_functions/challenge.py"
    ) == "student code\n"
    contents_request = requests[1][0]
    assert urlparse(contents_request.full_url).path.endswith(
        "/contents/exercises/week_03_functions/challenge.py"
    )
    assert parse_qs(urlparse(contents_request.full_url).query) == {"ref": [commit]}
