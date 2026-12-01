"""Helpers for interpreting repeated GitHub checks on a commit."""

from __future__ import annotations

from datetime import datetime


def latest_status_checks(checks: list[dict]) -> list[dict]:
    """Keep the newest check with each name, ignoring obsolete attempts."""
    latest: dict[str, tuple[datetime | None, int, dict]] = {}
    for index, check in enumerate(checks):
        name = check.get("name") or check.get("context") or check.get("workflowName") or ""
        key = name.casefold()
        if not key:
            continue
        timestamp = None
        for field in (
            "completedAt", "completed_at", "startedAt", "started_at",
            "updatedAt", "updated_at", "createdAt", "created_at",
        ):
            value = check.get(field)
            if value:
                try:
                    timestamp = datetime.fromisoformat(value)
                except (AttributeError, TypeError, ValueError):
                    timestamp = None
                if timestamp is not None:
                    break

        # GraphQL statusCheckRollup is normally newest-first. Keep its first
        # occurrence when timestamps are unavailable.
        current = latest.get(key)
        if current is None or (timestamp is not None and (
            current[0] is None or timestamp > current[0]
        )):
            latest[key] = (timestamp, index, check)

    return [entry[2] for entry in latest.values()]
