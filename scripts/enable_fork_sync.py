#!/usr/bin/env python3
"""Activate the scheduled course updates in the current student fork."""

from __future__ import annotations

import os

try:
    from .core.application.services.fork_workflow import ForkWorkflowInstaller
    from .core.setup import setup_container
except ImportError:  # Direct execution after a workspace sync.
    from core.application.services.fork_workflow import ForkWorkflowInstaller
    from core.setup import setup_container


def main() -> int:
    repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with setup_container(repo_dir) as container:
        container.get(ForkWorkflowInstaller).install()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
