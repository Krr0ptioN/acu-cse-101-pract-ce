"""Process adapter ports consumed by application services."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class ScheduledForkSyncInstallerPort(Protocol):
    def enable(self, repo_dir: str | Path) -> bool | None: ...


class ChallengeTestPort(Protocol):
    def run(self, repo_dir: str | Path, week: str) -> bool: ...


class PullRequestVerifierPort(Protocol):
    def verify(self, number: int, week: str) -> tuple[bool, str]: ...
