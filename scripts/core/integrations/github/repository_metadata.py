"""Interpret GitHub repository metadata consistently across use cases."""

from __future__ import annotations

from collections.abc import Mapping


class GitHubRepositoryMetadata:
    """Read fork and parent details from GitHub repository payloads."""

    def __init__(self, repository: Mapping[str, object]):
        self.repository = repository

    @property
    def is_fork(self) -> bool:
        return bool(self.repository.get("isFork", self.repository.get("fork", False)))

    def has_parent(self, repository_name: str) -> bool:
        parent = self.repository.get("parent")
        if not isinstance(parent, Mapping):
            return False

        full_name = parent.get("full_name") or self._owner_and_name(parent)
        return isinstance(full_name, str) and full_name.casefold() == repository_name.casefold()

    @staticmethod
    def _owner_and_name(parent: Mapping[str, object]) -> str:
        owner = parent.get("owner")
        owner_name = owner.get("login") if isinstance(owner, Mapping) else None
        name = parent.get("name")
        if not isinstance(owner_name, str) or not isinstance(name, str):
            return ""
        return f"{owner_name}/{name}"
