"""Re-trigger grading for open submission PRs that have no successful check."""

from __future__ import annotations

import argparse
import os
import time
from datetime import datetime, timezone

_GRADING_WORKFLOWS = {
    "main": "grading.yml",
    "student": "ta-grading.yml",
}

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


def _trigger_grading(api, repository: str, pull_request: dict) -> dict:
    """Dispatch trusted grading for this PR from the course's default branch."""
    number = int(pull_request.get("number") or pull_request.get("id"))
    current = api.pull_request(repository, number)
    base = current.get("base", {}).get("ref") or current.get("baseRefName")
    workflow = _GRADING_WORKFLOWS["main" if base == "main" else "student"]
    requested_at = datetime.now(timezone.utc)
    api.dispatch_workflow(
        repository,
        workflow,
        "main",
        {"pull_request_number": str(number)},
    )
    return {
        "workflow": workflow,
        "pull_request_number": number,
        "requested_at": requested_at,
    }


def _wait_for_grading_run(
    api, repository: str, workflow: str, pull_request_number: int,
    requested_at: datetime, timeout: int = 30,
):
    """Return the dispatched grading run, or None if GitHub did not queue one."""
    deadline = time.monotonic() + timeout
    while True:
        result = api.request(
            f"repos/{repository}/actions/runs",
            data={"event": "workflow_dispatch", "per_page": 100},
        )
        for run in result.get("workflow_runs", []):
            path = run.get("path", "").lower()
            created = datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
            if (
                path.endswith(f"/{workflow}")
                and created >= requested_at
                and run.get("display_title") == f"Grade submission PR #{pull_request_number}"
            ):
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
        run = _wait_for_grading_run(
            api,
            repository,
            trigger["workflow"],
            trigger["pull_request_number"],
            trigger["requested_at"],
        )
        if run is None:
            logger.error(f"GitHub did not queue a grading run for PR #{number}.")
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
