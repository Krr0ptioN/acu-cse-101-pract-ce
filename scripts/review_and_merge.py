#!/usr/bin/env python3
"""Command-line entry point for reviewing and merging student pull requests."""

from __future__ import annotations

import argparse
import os
import sys

try:
    from .core.application.config import COURSE_REPOSITORY
    from .core.application.services.review import (
        DEFAULT_COMMENT,
        PullRequestReviewService,
    )
    from .core.setup import setup_container, setup_github
except ImportError:  # Direct execution by course staff.
    from core.application.config import COURSE_REPOSITORY
    from core.application.services.review import (
        DEFAULT_COMMENT,
    )
    from core.setup import setup_container, setup_github


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=COURSE_REPOSITORY, help="GitHub repository (owner/name)")
    parser.add_argument("--pr", type=int, help="Specific PR number to process")
    parser.add_argument("--comment", default=DEFAULT_COMMENT, help="Comment to leave on merged PR")
    parser.add_argument("--limit", type=int, default=200, help="Maximum number of PRs to process")
    parser.add_argument("--dry-run", action="store_true", help="Inspect and test without writing")
    args = parser.parse_args()
    repo_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    with setup_container(
        repo_dir,
        pull_request_repository=args.repo,
        review_comment=args.comment,
    ) as container:
        service = container.get(PullRequestReviewService)
        api = setup_github(container)
        token = api.auth_token()
        if not token:
            print("Error: GitHub token required. Login with 'gh auth login' or export GH_TOKEN.", file=sys.stderr)
            return 1
        if args.pr:
            pull_requests = [api.pull_request(args.repo, args.pr)]
        else:
            pull_requests = api.open_pull_requests(args.repo, args.limit)
        return service.process_many(pull_requests, dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
