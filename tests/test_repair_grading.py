"""Selection rules for the grading recovery command."""

from scripts.core.integrations.github.ports import GitHubRequestError
from scripts.repair_grading import (
    _is_submission,
    _needs_grading,
    _repair_candidates,
    _toggle_repair_marker,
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


def test_repair_marker_toggles_without_changing_visible_body():
    body = "Submission details"
    marked = _toggle_repair_marker(body)
    assert "<!-- grading-repair -->" in marked
    assert _toggle_repair_marker(marked) == body


def test_grading_recovery_edits_pull_request_without_merging_its_base():
    calls = []

    class FakeGitHub:
        def request(self, path, method, data):
            calls.append(("request", path, method, data))

    _trigger_grading(
        FakeGitHub(),
        "teacher/course",
        {"number": 12, "body": "Submission"},
    )

    assert calls[0][0:3] == ("request", "repos/teacher/course/pulls/12", "PATCH")
    assert "<!-- grading-repair -->" in calls[0][3]["body"]


def test_grading_recovery_continues_after_a_pull_request_update_error():
    calls = []

    class FakeGitHub:
        def request(self, path, method, data):
            if path.endswith("/13"):
                raise GitHubRequestError(409, "Merge conflict")
            calls.append(("request", path, method, data))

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
    assert calls[0][1] == "repos/teacher/course/pulls/14"
