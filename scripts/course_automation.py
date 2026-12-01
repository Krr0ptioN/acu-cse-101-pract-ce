#!/usr/bin/env python3
"""Command-line entry point for course fork automation and PR routing."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

try:
    from .core.application.config import COURSE_REPOSITORY
    from .core.application.logging import LoggerPort
    from .core.application.preflight import (
        EnvironmentGuard,
        GitHubAuthenticationGuard,
        GitHubAuthenticationRequired,
    )
    from .core.application.services.course_automation import CourseAutomationService
    from .core.integrations.console.logger import RichLogger
    from .core.setup import setup_container
except ImportError:  # Direct execution from GitHub Actions.
    from core.application.config import COURSE_REPOSITORY
    from core.application.logging import LoggerPort
    from core.application.preflight import (
        EnvironmentGuard,
        GitHubAuthenticationGuard,
        GitHubAuthenticationRequired,
    )
    from core.application.services.course_automation import CourseAutomationService
    from core.integrations.console.logger import RichLogger
    from core.setup import setup_container


def load_pull_request_event(repository: str) -> dict:
    if repository.lower() != COURSE_REPOSITORY.lower():
        raise RuntimeError("Submission routing runs only in the course repository.")
    event_path = EnvironmentGuard().require("GITHUB_EVENT_PATH")["GITHUB_EVENT_PATH"]
    event = json.loads(Path(event_path).read_text())
    pull_request = event.get("pull_request") if isinstance(event, dict) else None
    if not isinstance(pull_request, dict):
        raise TypeError("GitHub event does not contain pull request metadata.")
    return pull_request


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", COURSE_REPOSITORY))
    parser.add_argument("--branches-only", action="store_true")
    args = parser.parse_args()

    repo_dir = Path(__file__).resolve().parent.parent
    logger = RichLogger()
    is_pull_request_event = os.environ.get("GITHUB_EVENT_NAME") == "pull_request_target"
    pull_request = {}
    if is_pull_request_event:
        try:
            pull_request = load_pull_request_event(args.repository)
        except (OSError, json.JSONDecodeError, RuntimeError, TypeError) as error:
            logger.error(f"Pull request event preflight failed: {error}")
            return 1

    fork_token = None if is_pull_request_event else os.environ.get("COURSE_SYNC_TOKEN")
    if not is_pull_request_event and args.repository.lower() != COURSE_REPOSITORY.lower():
        fork_token = None
        os.environ.pop("COURSE_SYNC_TOKEN", None)
    with setup_container(
        repo_dir,
        github_token=os.environ.get("GH_TOKEN"),
        course_sync_token=fork_token,
        branches_only=args.branches_only,
    ) as container:
        logger = container.get(LoggerPort)
        try:
            container.get(GitHubAuthenticationGuard).require(
                "GitHub authentication is required for course automation."
            )
        except GitHubAuthenticationRequired as error:
            logger.error(f"Error: {error}")
            return 1
        service = container.get(CourseAutomationService)
        if is_pull_request_event:
            service.route_event(args.repository, pull_request)
            return 0

        results = service.synchronize(args.repository)
        report = "## Course synchronization\n\n" + "\n".join(
            f"- {repository}: {status}" for repository, status in results
        ) + "\n"
        logger.info(report)
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(summary, "a") as output:
                output.write(report)
        return int(any(status.startswith(("BLOCKED:", "FAILED:")) for _, status in results))


if __name__ == "__main__":
    raise SystemExit(main())
