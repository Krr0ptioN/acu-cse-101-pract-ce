#!/usr/bin/env python3
"""Command-line entry point for the background student workspace watcher."""

from __future__ import annotations

import argparse
import os

try:
    from .core.application.services.auto_commit import AutoCommitDaemon
    from .core.setup import setup_container
except ImportError:  # Direct execution from the Codespaces lifecycle hook.
    from core.application.services.auto_commit import AutoCommitDaemon
    from core.setup import setup_container


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    repo_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    try:
        with setup_container(repo_dir, verbose=args.verbose) as container, container.get(
            AutoCommitDaemon
        ) as daemon:
            daemon.wait()
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
