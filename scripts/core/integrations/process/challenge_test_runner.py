"""Subprocess adapter that runs published challenge tests locally."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from wireup import injectable

from .ports import ChallengeTestPort


@injectable
class ChallengeTestRunner:
    """Run the trusted challenge tests for one selected week."""

    def __init__(self, process_runner=subprocess.run):
        self.process_runner = process_runner

    def run(self, repo_dir: str | Path, week: str) -> bool:
        week_dir = Path("exercises") / week
        full_path = Path(repo_dir) / week_dir
        if not full_path.is_dir():
            raise RuntimeError(f"Week directory not found: {week_dir}")
        challenge_test = week_dir / "test_challenge.py"
        target = str(challenge_test if (Path(repo_dir) / challenge_test).is_file() else week_dir)
        result = self.process_runner(
            [sys.executable, "-m", "pytest", "-v", target],
            cwd=str(repo_dir), check=False,
        )
        return result.returncode == 0


@injectable
def provide_challenge_test_port(runner: ChallengeTestRunner) -> ChallengeTestPort:
    return runner
