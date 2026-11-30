"""Output port for application progress and diagnostic messages."""

from __future__ import annotations

from contextlib import AbstractContextManager
from typing import Protocol


class LoggerPort(Protocol):
    """Minimal logging interface used by course application services."""

    def info(self, message: str) -> None: ...

    def success(self, message: str) -> None: ...

    def warning(self, message: str) -> None: ...

    def error(self, message: str) -> None: ...

    def group(self, title: str) -> AbstractContextManager[LoggerPort]: ...
