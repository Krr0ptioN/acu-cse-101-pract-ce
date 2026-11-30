"""Dispatch the current trusted grading workflow for open submission PRs."""

from __future__ import annotations

import argparse
import os

try:
    from .core.application.config import COURSE_REPOSITORY
except ImportError:  # Direct execution by course staff.
    from core.application.config import COURSE_REPOSITORY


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
    return not grading or any(
        (check.get("conclusion") or "").upper() != "SUCCESS" for check in grading
    )


def main() -> int:
    try:
        from .core.application.logging import LoggerPort
        from .core.application.preflight import (
            GitHubAuthenticationGuard,
            GitHubAuthenticationRequired,
        )
        from .core.integrations.github.ports import GitHubRequestError
        from .core.setup import setup_container, setup_github
    except ImportError:  # Direct execution by course staff.
        from core.application.logging import LoggerPort
        from core.application.preflight import (
            GitHubAuthenticationGuard,
            GitHubAuthenticationRequired,
        )
        from core.integrations.github.ports import GitHubRequestError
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
        for pr in candidates:
            number = int(pr.get("number") or pr.get("id"))
            if args.dry_run:
                logger.info(f"[Dry Run] Would dispatch Grading for PR #{number}.")
                continue
            try:
                api.dispatch_workflow(
                    args.repo, "grading.yml", "main", {"pr_number": str(number)}
                )
            except GitHubRequestError as error:
                if error.status_code == 422 and "workflow_dispatch" in str(error):
                    logger.error(
                        "Cannot dispatch Grading yet: merge the workflow_dispatch "
                        "change to the repository's default branch first."
                    )
                else:
                    logger.error(f"Could not dispatch Grading for PR #{number}: {error}")
                return 1
            logger.success(
                f"Queued Grading for PR #{number}; check the Actions run for its result."
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
