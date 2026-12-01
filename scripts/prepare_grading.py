"""Compatibility entry point for older grading workflows."""

from __future__ import annotations

try:
    from .grading import prepare_submission
except ImportError:  # Executed by older GitHub Actions workflows as a script.
    from grading import prepare_submission


def main() -> int:
    """Run the preparation command now provided by ``scripts/grading.py``."""
    return prepare_submission(None)


if __name__ == "__main__":
    raise SystemExit(main())
