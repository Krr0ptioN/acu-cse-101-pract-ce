#!/usr/bin/env python3
"""Command-line entry point for preparing the trusted grading workspace."""

from __future__ import annotations

import os
from pathlib import Path

try:
    from .core.application.services.grading import SubmissionPreparer
except ImportError:  # Direct execution in GitHub Actions.
    from core.application.services.grading import SubmissionPreparer


def main() -> int:
    SubmissionPreparer().prepare(Path.cwd(), Path("student-submission"), os.environ["HEAD_REF"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
