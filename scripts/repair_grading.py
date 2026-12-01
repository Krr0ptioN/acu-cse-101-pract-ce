"""Re-trigger grading for open submission PRs that have no successful check."""

from __future__ import annotations

import argparse
import os
import re
import time
from datetime import datetime

_REPAIR_MARKER = re.compile(r"\u200b?<!-- grading-repair(?::\d+)? -->")
_LEGACY_SUBMISSION_TITLE = re.compile(r"Submission:\s+(week_[^\s(]+)")

try:
    from .core.application.checks import latest_status_checks
    from .core.application.config import COURSE_REPOSITORY
    from .core.integrations.github.ports import GitHubRequestError
except ImportError:  # Direct execution by course staff.
    from core.application.checks import latest_status_checks
    from core.application.config import COURSE_REPOSITORY
    from core.integrations.github.ports import GitHubRequestError


def _is_submission(pr: dict) -> bool:
    head = pr.get("headRefName") or pr.get("head", {}).get("ref", "")
    base = pr.get("baseRefName") or pr.get("base", {}).get("ref", "")
    return head.startswith("submit/week_") and bool(base)


def _needs_grading(pr: dict) -> bool:
    checks = latest_status_checks(pr.get("statusCheckRollup") or [])
    grading = [
        check for check in checks
        if "grading" in (check.get("workflowName") or check.get("name") or "").lower()
        or (check.get("name") or "").lower() == "grade"
    ]
    return not any(
        (check.get("conclusion") or "").upper() == "SUCCESS" for check in grading
    )


def _submission_body(pull_request: dict, body: str) -> str:
    """Restore standard text if an earlier repair left only its marker."""
    if _REPAIR_MARKER.sub("", body).strip():
        return body
    match = _LEGACY_SUBMISSION_TITLE.search(pull_request.get("title") or "")
    base = pull_request.get("baseRefName") or pull_request.get("base", {}).get("ref")
    if not match or not base:
        return body
    return (
        f"Automated submission for `{match.group(1)}`.\n\n"
        f"Local challenge tests passed. Merge into `{base}` to retain this student's work."
    )


def _toggle_repair_marker(body: str, nonce: int | None = None) -> str:
    """Append a unique invisible marker so each update emits a PR event."""
    visible_body = _REPAIR_MARKER.sub("", body).rstrip()
    marker = f"\u200b<!-- grading-repair:{nonce or time.time_ns()} -->"
    return f"{visible_body}\n\n{marker}" if visible_body else marker


def _trigger_grading(api, repository: str, pull_request: dict) -> dict:
    """Edit hidden PR metadata to emit an edited event for its grading workflow."""
    number = int(pull_request.get("number") or pull_request.get("id"))
    current = api.pull_request(repository, number)
    body = _submission_body(current, current.get("body") or "")
    updated = api.request(
        f"repos/{repository}/pulls/{number}",
        "PATCH",
        {"body": _toggle_repair_marker(body)},
    )
    return {"head_sha": current["head"]["sha"], "updated_at": updated["updated_at"]}


def _wait_for_grading_run(
    api, repository: str, head_sha: str, updated_at: str, timeout: int = 30
):
    """Return the new PR grading run, or None if GitHub did not queue one."""
    requested = datetime.fromisoformat(updated_at)
    deadline = time.monotonic() + timeout
    while True:
        result = api.request(
            f"repos/{repository}/actions/runs",
            data={"head_sha": head_sha, "event": "pull_request", "per_page": 100},
        )
        for run in result.get("workflow_runs", []):
            path = run.get("path", "").lower()
            created = datetime.fromisoformat(run["created_at"])
            if path.endswith(("/grading.yml", "/ta-grading.yml")) and created >= requested:
                return run
        if time.monotonic() >= deadline:
            return None
        time.sleep(2)


def _repair_candidates(api, repository: str, candidates: list[dict], logger, dry_run: bool) -> int:
    failures = 0
    for pr in candidates:
        number = int(pr.get("number") or pr.get("id"))
        if dry_run:
            logger.info(f"[Dry Run] Would edit PR #{number} metadata to re-trigger Grading.")
            continue
        try:
            trigger = _trigger_grading(api, repository, pr)
        except GitHubRequestError as error:
            logger.error(f"Could not re-trigger Grading for PR #{number}: {error}")
            failures += 1
            continue
        run = _wait_for_grading_run(api, repository, trigger["head_sha"], trigger["updated_at"])
        if run is None:
            # The first PR edit also lets course-sync copy newly merged workflow
            # definitions onto the student's base branch. Try once more after that
            # sync window so the branch's newly available workflow can run.
            trigger = _trigger_grading(api, repository, pr)
            run = _wait_for_grading_run(
                api, repository, trigger["head_sha"], trigger["updated_at"]
            )
        if run is None:
            logger.error(f"PR #{number} was edited twice, but GitHub did not create a new Grading run.")
            failures += 1
            continue
        logger.info(f"Grading run started for PR #{number}: {run['html_url']}")
    return int(failures > 0)


def main() -> int:
    try:
        from .core.application.logging import LoggerPort
        from .core.application.preflight import (
            GitHubAuthenticationGuard,
            GitHubAuthenticationRequired,
        )
        from .core.setup import setup_container, setup_github
    except ImportError:  # Direct execution by course staff.
        from core.application.logging import LoggerPort
        from core.application.preflight import (
            GitHubAuthenticationGuard,
            GitHubAuthenticationRequired,
        )
        from core.setup import setup_container, setup_github

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=COURSE_REPOSITORY, help="GitHub repository (owner/name)")
    parser.add_argument(
        "--pr", type=int, action="append", help="Repair a specific PR (repeatable)"
    )
    parser.add_argument("--dry-run", action="store_true", help="Show candidate PRs without triggering runs")
    args = parser.parse_args()
    repo_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    with setup_container(repo_dir, pull_request_repository=args.repo) as container:
        logger = container.get(LoggerPort)
        try:
            container.get(GitHubAuthenticationGuard).require(
                "GitHub token required. Login with 'gh auth login' or export GH_TOKEN."
            )
        except GitHubAuthenticationRequired as error:
            logger.error(f"Error: {error}")
            return 1
        api = setup_github(container)
        pull_requests = (
            [api.pull_request(args.repo, number) for number in args.pr]
            if args.pr
            else api.open_pull_requests(args.repo, 1000)
        )
        candidates = [
            pr for pr in pull_requests
            if _is_submission(pr) and (args.pr is not None or _needs_grading(pr))
        ]
        if not candidates:
            logger.info("No open submission PRs need grading.")
            return 0
        return _repair_candidates(api, args.repo, candidates, logger, args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
