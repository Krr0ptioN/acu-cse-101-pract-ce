"""Re-trigger grading for open submission PRs that have no successful check."""

from __future__ import annotations

import argparse
import os

_REPAIR_MARKER = "<!-- grading-repair -->"

try:
    from .core.application.config import COURSE_REPOSITORY
    from .core.integrations.github.ports import GitHubRequestError
except ImportError:  # Direct execution by course staff.
    from core.application.config import COURSE_REPOSITORY
    from core.integrations.github.ports import GitHubRequestError


def _is_submission(pr: dict) -> bool:
    head = pr.get("headRefName") or pr.get("head", {}).get("ref", "")
    base = pr.get("baseRefName") or pr.get("base", {}).get("ref", "")
    return head.startswith("submit/week_") and bool(base)


def _needs_grading(pr: dict) -> bool:
    checks = pr.get("statusCheckRollup") or []
    grading = [
        check for check in checks
        if "grading" in (check.get("workflowName") or check.get("name") or "").lower()
        or (check.get("name") or "").lower() == "grade"
    ]
    return not any(
        (check.get("conclusion") or "").upper() == "SUCCESS" for check in grading
    )


def _toggle_repair_marker(body: str) -> str:
    """Edit hidden PR body metadata to emit a pull_request edited event."""
    if _REPAIR_MARKER in body:
        return body.replace(f"\n\n{_REPAIR_MARKER}", "", 1).replace(
            _REPAIR_MARKER, "", 1
        )
    visible_body = body.rstrip()
    return f"{visible_body}\n\n{_REPAIR_MARKER}" if visible_body else _REPAIR_MARKER


def _trigger_grading(api, repository: str, pull_request: dict) -> None:
    """Edit hidden PR metadata to emit an edited event for its grading workflow."""
    number = int(pull_request.get("number") or pull_request.get("id"))
    api.request(
        f"repos/{repository}/pulls/{number}",
        "PATCH",
        {"body": _toggle_repair_marker(pull_request.get("body") or "")},
    )


def _repair_candidates(api, repository: str, candidates: list[dict], logger, dry_run: bool) -> int:
    failures = 0
    for pr in candidates:
        number = int(pr.get("number") or pr.get("id"))
        if dry_run:
            logger.info(f"[Dry Run] Would edit PR #{number} metadata to re-trigger Grading.")
            continue
        try:
            _trigger_grading(api, repository, pr)
        except GitHubRequestError as error:
            logger.error(f"Could not re-trigger Grading for PR #{number}: {error}")
            failures += 1
            continue
        logger.info(
            f"Edited PR #{number}; confirm the new Grading run passes before considering it repaired."
        )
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
    parser.add_argument("--pr", type=int, help="Repair one pull request")
    parser.add_argument("--dry-run", action="store_true", help="Show dispatches without starting runs")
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
            [api.pull_request(args.repo, args.pr)]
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
