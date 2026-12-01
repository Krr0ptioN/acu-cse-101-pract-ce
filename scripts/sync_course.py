#!/usr/bin/env python3
"""Command-line entry point for synchronizing the course workspace."""

from __future__ import annotations

import os
import sys

try:
    from .core.application.services.course_sync import CourseSyncService
    from .core.integrations.console.logger import RichLogger
    from .core.setup import setup_container, setup_git
except ImportError:  # Direct execution from a Codespace task.
    from core.application.services.course_sync import CourseSyncService
    from core.integrations.console.logger import RichLogger
    from core.setup import setup_container, setup_git


def main() -> int:
    repo_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    try:
        with setup_container(repo_dir) as container:
            git = setup_git(container)
            with git.lock_factory(repo_dir, git.runner):
                container.get(CourseSyncService).synchronize(repo_dir)
    except RuntimeError as error:
        RichLogger().error(f"Course sync could not finish: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
