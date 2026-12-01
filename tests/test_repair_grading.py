"""Selection rules for the grading recovery command."""

from datetime import datetime

from scripts.core.integrations.github.ports import GitHubRequestError
from scripts.repair_grading import (
    _is_submission,
    _needs_grading,
    _repair_candidates,
    _trigger_grading,
)


def test_only_submission_branch_pull_requests_are_selected():
    assert _is_submission({"headRefName": "submit/week_03_functions", "baseRefName": "student"})
    assert not _is_submission({"headRefName": "feature/docs", "baseRefName": "main"})


def test_grading_is_needed_when_missing_or_unsuccessful():
    assert _needs_grading({"statusCheckRollup": []})
    assert _needs_grading({"statusCheckRollup": [{"name": "Grading", "conclusion": "FAILURE"}]})
    assert not _needs_grading({"statusCheckRollup": [
        {"name": "grade", "conclusion": "FAILURE"},
        {"workflowName": "Grading", "conclusion": "SUCCESS"},
    ]})
    assert not _needs_grading({"statusCheckRollup": [{"workflowName": "Grading", "conclusion": "SUCCESS"}]})


def test_recovery_uses_the_latest_grading_attempt():
    assert not _needs_grading({"statusCheckRollup": [
        {"name": "grade", "conclusion": "SUCCESS", "completedAt": "2026-12-01T04:16:35Z"},
        {"name": "grade", "conclusion": "FAILURE", "completedAt": "2026-11-30T21:51:01Z"},
    ]})
    assert _needs_grading({"statusCheckRollup": [
        {"name": "grade", "conclusion": "FAILURE", "completedAt": "2026-12-01T04:16:35Z"},
        {"name": "grade", "conclusion": "SUCCESS", "completedAt": "2026-11-30T21:51:01Z"},
    ]})


def test_grading_recovery_dispatches_trusted_workflow_from_main():
    calls = []

    class FakeGitHub:
        def pull_request(self, repository, number):
            return {
                "number": number,
                "base": {"ref": "ada"},
            }

        def dispatch_workflow(self, repository, workflow, ref, inputs):
            calls.append((repository, workflow, ref, inputs))

    trigger = _trigger_grading(
        FakeGitHub(),
        "teacher/course",
        {"number": 12},
    )

    assert calls == [(
        "teacher/course",
        "ta-grading.yml",
        "main",
        {"pull_request_number": "12"},
    )]
    assert trigger["workflow"] == "ta-grading.yml"
    assert trigger["pull_request_number"] == 12


def test_main_base_submission_uses_main_grading_workflow():
    class FakeGitHub:
        def pull_request(self, _repository, _number):
            return {"base": {"ref": "main"}}

        def dispatch_workflow(self, _repository, workflow, _ref, _inputs):
            assert workflow == "grading.yml"

    assert _trigger_grading(FakeGitHub(), "teacher/course", {"number": 12})[
        "workflow"
    ] == "grading.yml"


def test_recovery_waits_for_a_new_pull_request_grading_run():
    class FakeGitHub:
        def request(self, path, data):
            assert path == "repos/teacher/course/actions/runs"
            assert data["event"] == "workflow_dispatch"
            return {"workflow_runs": [{
                "path": ".github/workflows/ta-grading.yml",
                "display_title": "Grade submission PR #15",
                "created_at": "2026-11-30T22:00:01+00:00",
                "html_url": "https://example.test/run",
            }]}

    from scripts.repair_grading import _wait_for_grading_run

    run = _wait_for_grading_run(
        FakeGitHub(),
        "teacher/course",
        "ta-grading.yml",
        15,
        datetime.fromisoformat("2026-11-30T22:00:00+00:00"),
    )

    assert run["html_url"] == "https://example.test/run"


def test_grading_recovery_continues_after_a_workflow_dispatch_error(monkeypatch):
    from scripts import repair_grading

    monkeypatch.setattr(
        repair_grading,
        "_wait_for_grading_run",
        lambda *_args: {"html_url": "https://example.test/run"},
    )
    calls = []

    class FakeGitHub:
        def pull_request(self, repository, number):
            return {
                "number": number,
                "base": {"ref": "ada"},
            }

        def dispatch_workflow(self, repository, workflow, ref, inputs):
            if inputs["pull_request_number"] == "13":
                raise GitHubRequestError(409, "Merge conflict")
            calls.append((repository, workflow, ref, inputs))

    class Logger:
        def error(self, _message):
            pass

        def success(self, _message):
            pass

        def info(self, _message):
            pass

    result = _repair_candidates(
        FakeGitHub(),
        "teacher/course",
        [
        {"number": 13},
        {"number": 14},
        ],
        Logger(),
        dry_run=False,
    )

    assert result == 1
    assert calls == [(
        "teacher/course", "ta-grading.yml", "main", {"pull_request_number": "14"}
    )]


def test_grading_recovery_dispatches_only_once(monkeypatch):
    from scripts import repair_grading

    monkeypatch.setattr(
        repair_grading,
        "_wait_for_grading_run",
        lambda *_args: {"html_url": "https://example.test/run"},
    )
    dispatches = []

    class FakeGitHub:
        def pull_request(self, repository, number):
            return {
                "number": number,
                "base": {"ref": "ada"},
            }

        def dispatch_workflow(self, *_args):
            dispatches.append(_args)

    class Logger:
        def error(self, _message):
            raise AssertionError(_message)

        def info(self, _message):
            pass

    assert _repair_candidates(
        FakeGitHub(), "teacher/course", [{"number": 15}], Logger(), dry_run=False
    ) == 0
    assert len(dispatches) == 1
