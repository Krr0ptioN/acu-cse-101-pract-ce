#!/usr/bin/env python3
"""Resolve trusted GitHub metadata for a student submission grading run."""

from __future__ import annotations

import os

try:
    from .core.application.services.grading import GradingContextResolver
    from .core.setup import setup_container
except ImportError:  # Direct execution in GitHub Actions.
    from core.application.services.grading import GradingContextResolver
    from core.setup import setup_container


def main() -> int:
    with setup_container(
        os.getcwd(), github_token=os.environ["GH_TOKEN"]
    ) as container:
        values = container.get(GradingContextResolver).resolve(os.environ["PR_NUMBER"])
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            output.writelines(f"{key}={value}\n" for key, value in values.items())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
