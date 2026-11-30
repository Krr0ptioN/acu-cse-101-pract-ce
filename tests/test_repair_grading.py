"""Selection rules for the grading recovery command."""

from scripts.repair_grading import _is_submission, _needs_grading, _toggle_repair_marker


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
