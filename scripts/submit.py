#!/usr/bin/env python3
"""Command-line entry point for testing and submitting one exercise week."""

from __future__ import annotations

import argparse
import os
import sys

try:
    from .core.application.logging import LoggerPort
    from .core.application.services.submission import (
        DetectedWeekSelection,
        ExplicitWeekSelection,
        InteractiveWeekSelection,
        NonInteractiveWeekSelection,
        SubmissionWorkflow,
        WeekSelectionStrategy,
    )
    from .core.setup import setup_container
except ImportError:  # Direct execution from a Codespace task.
    from core.application.logging import LoggerPort
    from core.application.services.submission import (
        DetectedWeekSelection,
        ExplicitWeekSelection,
        InteractiveWeekSelection,
        NonInteractiveWeekSelection,
        SubmissionWorkflow,
        WeekSelectionStrategy,
    )
    from core.setup import setup_container


def acquire_strategy(args: argparse.Namespace, logger: LoggerPort) -> WeekSelectionStrategy:
    if args.week:
        return ExplicitWeekSelection(args.week)
    elif args.file or args.test_only:
        return DetectedWeekSelection(file_path=args.file)
    elif sys.stdin.isatty():
        return InteractiveWeekSelection(output=logger.info)
    else:
        return NonInteractiveWeekSelection()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--week", help="Target week to test/submit (e.g., 'week_01_intro')")
    parser.add_argument("--file", help="Active exercise file path for detecting the week")
    parser.add_argument("--test-only", action="store_true", help="Only run tests")
    args = parser.parse_args()
    repo_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    with setup_container(repo_dir) as container:
        logger = container.get(LoggerPort)
        workflow = container.get(SubmissionWorkflow)
        catalog = workflow.service.catalog
        strategy = acquire_strategy(args, logger)

        try:
            week = strategy.select(catalog)
        except (RuntimeError, ValueError, KeyError) as error:
            logger.error(f"Could not choose a submission week: {error}")
            return 1 if args.test_only or args.week or args.file or sys.stdin.isatty() else 2

        if not workflow.run(week, test_only=args.test_only):
            logger.error("❌ Some tests failed. Review the failures, fix your code, and try again.")
            return 1
        logger.success(f"✅ All tests for {week} PASSED!")
        if args.test_only:
            logger.info("Test run completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
