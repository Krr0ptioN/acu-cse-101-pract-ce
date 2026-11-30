"""Process adapter for the optional fork-workflow setup entry point."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Annotated

from wireup import Inject, injectable

from .ports import ScheduledForkSyncInstallerPort


class ForkSyncScriptInstaller:
    """Run the existing enable_fork_sync CLI without leaking process calls inward."""

    def __init__(self, script: str | Path, process_runner=subprocess.run):
        self.script = Path(script)
        self.process_runner = process_runner

    def enable(self, repo_dir: str | Path) -> bool | None:
        repo_dir = Path(repo_dir)
        if not self.script.is_file():
            return None
        result = self.process_runner(
            [sys.executable, str(self.script)], cwd=repo_dir,
            capture_output=True, text=True, check=False,
        )
        return result.returncode == 0


@injectable
def provide_scheduled_fork_sync_installer(
    repo_dir: Annotated[Path, Inject(config="repo_dir")],
) -> ScheduledForkSyncInstallerPort:
    return ForkSyncScriptInstaller(repo_dir / "scripts/enable_fork_sync.py")
