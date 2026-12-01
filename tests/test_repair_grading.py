"""Selection rules for the grading recovery command."""

from scripts.core.integrations.github.ports import GitHubRequestError
from scripts.repair_grading import (
    _is_submission,
    _needs_grading,
    _repair_candidates,
    _submission_body,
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


def test_recovery_uses_the_latest_grading_attempt():
    assert not _needs_grading({"statusCheckRollup": [
        {"name": "grade", "conclusion": "SUCCESS", "completedAt": "2026-12-01T04:16:35Z"},
        {"name": "grade", "conclusion": "FAILURE", "completedAt": "2026-11-30T21:51:01Z"},
    ]})
    assert _needs_grading({"statusCheckRollup": [
        {"name": "grade", "conclusion": "FAILURE", "completedAt": "2026-12-01T04:16:35Z"},
        {"name": "grade", "conclusion": "SUCCESS", "completedAt": "2026-11-30T21:51:01Z"},
    ]})


def test_repair_marker_is_unique_and_preserves_visible_body():
    body = "Submission details"
    marked = _toggle_repair_marker(body, nonce=1)
    assert marked.endswith("\u200b<!-- grading-repair:1 -->")
    assert marked.startswith(body)
    assert _toggle_repair_marker(marked, nonce=2) == (
        f"{body}\n\n\u200b<!-- grading-repair:2 -->"
    )


def test_submission_body_restores_known_automated_submission_template():
    pr = {"title": "Submission: week_11_classes_functions (ada)", "baseRefName": "ada"}
    restored = _submission_body(pr, "<!-- grading-repair -->")

    assert restored == (
        "Automated submission for `week_11_classes_functions`.\n\n"
        "Local challenge tests passed. Merge into `ada` to retain this student's work."
    )


def test_grading_recovery_edits_pull_request_without_merging_its_base():
    calls = []

    class FakeGitHub:
        def pull_request(self, repository, number):
            return {
                "number": number,
                "title": "Submission: week_03_functions (ada)",
                "baseRefName": "ada",
                "head": {"sha": "a" * 40},
                "body": "Submission",
            }

        def request(self, path, method, data):
            calls.append(("request", path, method, data))
            return {"updated_at": "2026-11-30T22:00:00Z"}

    trigger = _trigger_grading(
        FakeGitHub(),
        "teacher/course",
        {"number": 12},
    )

    assert calls[0][0:3] == ("request", "repos/teacher/course/pulls/12", "PATCH")
    assert "<!-- grading-repair:" in calls[0][3]["body"]
    assert trigger["head_sha"] == "a" * 40


def test_recovery_waits_for_a_new_pull_request_grading_run():
    class FakeGitHub:
        def request(self, path, data):
            assert path == "repos/teacher/course/actions/runs"
            assert data["head_sha"] == "a" * 40
            return {"workflow_runs": [{
                "path": ".github/workflows/ta-grading.yml",
                "created_at": "2026-11-30T22:00:01Z",
                "html_url": "https://example.test/run",
            }]}

    from scripts.repair_grading import _wait_for_grading_run

    run = _wait_for_grading_run(
        FakeGitHub(), "teacher/course", "a" * 40, "2026-11-30T22:00:00Z"
    )

    assert run["html_url"] == "https://example.test/run"


def test_grading_recovery_continues_after_a_pull_request_update_error(monkeypatch):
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
                "title": "Submission: week_03_functions (ada)",
                "baseRefName": "ada",
                "head": {"sha": "a" * 40},
                "body": "Submission",
            }

        def request(self, path, method, data):
            if path.endswith("/13"):
                raise GitHubRequestError(409, "Merge conflict")
            calls.append(("request", path, method, data))
            return {"updated_at": "2026-11-30T22:00:00Z"}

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


def test_grading_recovery_retries_after_base_workflow_sync(monkeypatch):
    from scripts import repair_grading

    results = iter((None, {"html_url": "https://example.test/run"}))
    monkeypatch.setattr(
        repair_grading,
        "_wait_for_grading_run",
        lambda *_args: next(results),
    )
    edits = []

    class FakeGitHub:
        def pull_request(self, repository, number):
            return {
                "number": number,
                "title": "Submission: week_03_functions (ada)",
                "baseRefName": "ada",
                "head": {"sha": "a" * 40},
                "body": "Submission",
            }

        def request(self, path, method, data):
            edits.append(data["body"])
            return {"updated_at": "2026-11-30T22:00:00Z"}

    class Logger:
        def error(self, _message):
            raise AssertionError(_message)

        def info(self, _message):
            pass

    assert _repair_candidates(
        FakeGitHub(), "teacher/course", [{"number": 15}], Logger(), dry_run=False
    ) == 0
    assert len(edits) == 2
    assert edits[0] != edits[1]
