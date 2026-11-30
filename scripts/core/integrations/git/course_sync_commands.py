"""Focused Git commands used to synchronize a student workspace."""

from __future__ import annotations

from pathlib import Path

from .ports import LocalGitRepositoryPort


class ConfigureCourseWorkspaceCommand:
    """Restore trusted scripts and normalize file mode before merging."""

    def __init__(self, git: LocalGitRepositoryPort, repo_dir: Path):
        self.git = git
        self.repo_dir = repo_dir

    def execute(self) -> None:
        self.git.run(["config", "core.filemode", "false"], self.repo_dir)
        self.git.run(["checkout", "HEAD", "--", "scripts/"], self.repo_dir)


class FetchCourseUpdatesCommand:
    """Fetch upstream main, unshallowing a clone when required."""

    def __init__(self, git: LocalGitRepositoryPort, repo_dir: Path):
        self.git = git
        self.repo_dir = repo_dir

    def execute(self) -> None:
        self._fetch_upstream_main()
        self.git.checked(["branch", "-f", "main", "upstream/main"], self.repo_dir)

    def _fetch_upstream_main(self) -> None:
        arguments = ["fetch"]
        if self._is_shallow_clone():
            arguments.append("--unshallow")
        arguments.extend(["upstream", "+refs/heads/main:refs/remotes/upstream/main"])
        self.git.checked(arguments, self.repo_dir)

    def _is_shallow_clone(self) -> bool:
        result = self.git.checked(
            ["rev-parse", "--is-shallow-repository"], self.repo_dir
        )
        return result.stdout.strip() == "true"


class MergeCourseUpdatesCommand:
    """Merge published course materials, aborting failed merges cleanly."""

    def __init__(self, git: LocalGitRepositoryPort, repo_dir: Path):
        self.git = git
        self.repo_dir = repo_dir

    def execute(self) -> None:
        result = self.git.run(
            ["merge", "-X", "ours", "main", "-m", "Sync: pull newly published course exercises"],
            self.repo_dir,
        )
        if result.returncode:
            self._raise_merge_error(result.stderr.strip() or result.stdout.strip())

    def _raise_merge_error(self, detail: str) -> None:
        aborted = self.git.run(["merge", "--abort"], self.repo_dir)
        if aborted.returncode:
            detail += "\nPlease ask your TA to help resolve the merge state."
        raise RuntimeError(detail)


class MergeForkWorkspaceCommand:
    """Merge the fork's saved workspace history when its branch exists."""

    def __init__(self, git: LocalGitRepositoryPort, repo_dir: Path, branch: str):
        self.git = git
        self.repo_dir = repo_dir
        self.branch = branch

    def execute(self) -> None:
        self.git.checked(
            ["fetch", "origin", "+refs/heads/*:refs/remotes/origin/*"], self.repo_dir
        )
        remote_ref = f"refs/remotes/origin/{self.branch}"
        if not self._remote_branch_exists(remote_ref):
            return
        self._merge_saved_workspace(remote_ref)

    def _remote_branch_exists(self, remote_ref: str) -> bool:
        return self.git.run(
            ["show-ref", "--verify", "--quiet", remote_ref], self.repo_dir
        ).returncode == 0

    def _merge_saved_workspace(self, remote_ref: str) -> None:
        result = self.git.run(
            ["merge", "-X", "ours", remote_ref, "-m", "Sync fork workspace history"],
            self.repo_dir,
        )
        if result.returncode:
            self.git.run(["merge", "--abort"], self.repo_dir)
            raise RuntimeError(result.stderr.strip() or result.stdout.strip())


class PushWorkspaceCommand:
    """Back up the synchronized workspace branch to the student's fork."""

    def __init__(self, git: LocalGitRepositoryPort, repo_dir: Path, branch: str):
        self.git = git
        self.repo_dir = repo_dir
        self.branch = branch

    def execute(self) -> None:
        self.git.checked(
            ["push", "origin", f"HEAD:refs/heads/{self.branch}"], self.repo_dir
        )
