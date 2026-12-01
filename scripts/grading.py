"""Resolve a trusted submission or prepare it for automated grading."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

try:
    from .core.application.preflight import requires_environment
    from .core.application.services.grading import (
        GradingContextResolver,
        SubmissionPreparer,
    )
    from .core.integrations.console.logger import RichLogger
    from .core.setup import setup_container
except ImportError:  # Direct execution in GitHub Actions.
    from core.application.preflight import requires_environment
    from core.application.services.grading import (
        GradingContextResolver,
        SubmissionPreparer,
    )
    from core.integrations.console.logger import RichLogger
    from core.setup import setup_container


_LOGGER = RichLogger()


@requires_environment("GH_TOKEN", "PR_NUMBER", "GITHUB_OUTPUT", on_error=_LOGGER.error)
def resolve_submission(_args) -> int:
    with setup_container(os.getcwd(), github_token=os.environ["GH_TOKEN"]) as container:
        values = container.get(GradingContextResolver).resolve(os.environ["PR_NUMBER"])
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            output.writelines(f"{key}={value}\n" for key, value in values.items())
    return 0


@requires_environment("HEAD_REF", on_error=_LOGGER.error)
def prepare_submission(_args) -> int:
    SubmissionPreparer().prepare(
        Path.cwd(), Path("student-submission"), os.environ["HEAD_REF"]
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("resolve", help="Validate the pull request and emit its trusted head")
    commands.add_parser("prepare", help="Copy student exercise files over trusted course tests")
    args = parser.parse_args()
    if args.command == "resolve":
        return resolve_submission(args)
    return prepare_submission(args)


if __name__ == "__main__":
    raise SystemExit(main())
