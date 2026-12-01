#!/usr/bin/env python3
"""Command-line entry point for reviewing and merging student pull requests."""

from __future__ import annotations

import argparse
import os
from datetime import datetime
from zoneinfo import ZoneInfo

try:
    from .core.application.config import COURSE_REPOSITORY
    from .core.application.logging import LoggerPort
    from .core.application.preflight import (
        GitHubAuthenticationGuard,
        GitHubAuthenticationRequired,
    )
    from .core.application.services.review import (
        DEFAULT_COMMENT,
        PullRequestReviewService,
    )
    from .core.setup import setup_container, setup_github
except ImportError:  # Direct execution by course staff.
    from core.application.config import COURSE_REPOSITORY
    from core.application.logging import LoggerPort
    from core.application.preflight import (
        GitHubAuthenticationGuard,
        GitHubAuthenticationRequired,
    )
    from core.application.services.review import (
        DEFAULT_COMMENT,
        PullRequestReviewService,
    )
    from core.setup import setup_container, setup_github


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=COURSE_REPOSITORY, help="GitHub repository (owner/name)")
    parser.add_argument("--pr", type=int, help="Specific PR number to process")
    parser.add_argument("--comment", default=DEFAULT_COMMENT, help="Comment to leave on merged PR")
    parser.add_argument("--limit", type=int, default=1000, help="Maximum number of PRs to process")
    parser.add_argument("--dry-run", action="store_true", help="Inspect and test without writing")
    parser.add_argument(
        "--daily-batch", action="store_true",
        help="Process only the PR bucket assigned to today's Europe/Istanbul weekday",
    )
    parser.add_argument(
        "--require-ci", action="store_true",
        help="Require a successful Grading check; do not run tests locally",
    )
    args = parser.parse_args()
    repo_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    with setup_container(
        repo_dir,
        pull_request_repository=args.repo,
        review_comment=args.comment,
    ) as container:
        logger = container.get(LoggerPort)
        try:
            container.get(GitHubAuthenticationGuard).require(
                "GitHub token required. Login with 'gh auth login' or export GH_TOKEN."
            )
        except GitHubAuthenticationRequired as error:
            logger.error(f"Error: {error}")
            return 1
        service = container.get(PullRequestReviewService)
        api = setup_github(container)
        if args.pr:
            pull_requests = [api.pull_request(args.repo, args.pr)]
        else:
            pull_requests = api.open_pull_requests(args.repo, args.limit)
        if args.daily_batch:
            weekday = datetime.now(ZoneInfo("Europe/Istanbul")).weekday()
            pull_requests = [
                pr for pr in pull_requests
                if _head_ref(pr).startswith("submit/")
                and int(pr["number"]) % 7 == weekday
            ]
            logger.info(f"Processing daily submission bucket {weekday + 1}/7.")
        return service.process_many(
            pull_requests,
            dry_run=args.dry_run,
            require_ci=args.require_ci or args.daily_batch,
        )


def _head_ref(pull_request: dict) -> str:
    return pull_request.get("headRefName") or pull_request.get("head", {}).get("ref", "")


if __name__ == "__main__":
    raise SystemExit(main())
