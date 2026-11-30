"""Student workspace synchronization workflow."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

from wireup import injectable

from ...integrations.git.ports import CourseSyncRepositoryPort, StudentWorkspacePort
from ...integrations.process.ports import ScheduledForkSyncInstallerPort

DEFAULT_UPSTREAM_URL = os.environ.get(
    "COURSE_UPSTREAM_URL", "https://github.com/Krr0ptioN/acu-cse-101-pract-ce.git"
)
STUDENT_WORK_BRANCH = "workspace"


@injectable
class CourseSyncService:
    """Facade that saves student work, merges course updates, and backs up."""

    def __init__(
        self,
        workspace: StudentWorkspacePort,
        repository: CourseSyncRepositoryPort,
        scheduled_sync_installer: ScheduledForkSyncInstallerPort,
        *,
        upstream_url: str = DEFAULT_UPSTREAM_URL,
        output: Callable[[str], None] = print,
    ):
        self.workspace = workspace
        self.repository = repository
        self.scheduled_sync_installer = scheduled_sync_installer
        self.upstream_url = upstream_url
        self.output = output

    def synchronize(self, repo_dir: str | Path) -> None:
        repo_dir = Path(repo_dir)

        self.output("\n=== 🔄 ACU CSE 101: Syncing Weekly Course Materials ===\n")

        branch, saved = self.workspace.prepare_for_course_sync(repo_dir, self.upstream_url)

        if saved:
            self.output("💾 Auto-saving current work before synchronization...")

        self.output("📡 Checking for newly released challenges and workshops from upstream...")
        self.output(f"📦 Merging newly published course challenges into '{branch}'...")
        self.repository.synchronize(repo_dir, branch)

        self.output("\n🎉 Your local workspace is fully up to date.")
        self.output(f"Newly published challenges are available on '{branch}'.")
        self.output("\n☁️ Backing up your workspace to your GitHub fork...")
        self.repository.backup_workspace(repo_dir, branch)
        self.output("✅ Fork synchronized.\n")
        enabled = self.scheduled_sync_installer.enable(repo_dir)
        if enabled is False:
            self.output("ℹ️ Note: Automatic scheduled workflow could not be registered yet. Local sync succeeded.")
        elif enabled is True:
            self.output("📅 Automatic updates enabled: Mondays at 14:30 Istanbul time.")

