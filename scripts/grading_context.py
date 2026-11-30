"""Compatibility entry point for older grading workflows."""

from __future__ import annotations

try:
    from .grading import resolve_submission
except ImportError:  # Executed by older GitHub Actions workflows as a script.
    from grading import resolve_submission


def main() -> int:
    """Run the submission resolver now provided by ``scripts/grading.py``."""
    return resolve_submission(None)


if __name__ == "__main__":
    raise SystemExit(main())
