"""Rich-backed console logger with composable scoped log groups."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import ClassVar

from rich.console import Console, Group, RenderableType
from rich.panel import Panel
from rich.text import Text
from wireup import injectable

from ...application.logging import LoggerPort


@dataclass
class _LogGroup:
    title: str
    entries: list[RenderableType] = field(default_factory=list)


class RichLogger:
    """Format terminal messages and collect scoped output into Rich panels."""

    _STYLES: ClassVar[dict[str, str]] = {
        "INFO": "cyan",
        "SUCCESS": "green",
        "WARNING": "yellow",
        "ERROR": "red",
    }

    def __init__(
        self,
        console: Console | None = None,
        error_console: Console | None = None,
    ):
        self.console = console or Console()
        self.error_console = error_console or Console(stderr=True)
        self._groups: ContextVar[tuple[_LogGroup, ...]] = ContextVar(
            f"rich_logger_groups_{id(self)}", default=()
        )

    def info(self, message: str) -> None:
        self._write("INFO", message)

    def success(self, message: str) -> None:
        self._write("SUCCESS", message)

    def warning(self, message: str) -> None:
        self._write("WARNING", message)

    def error(self, message: str) -> None:
        self._write("ERROR", message)

    @contextmanager
    def group(self, title: str) -> Generator[LoggerPort, None, None]:
        group = _LogGroup(title)
        token = self._groups.set((*self._groups.get(), group))
        try:
            yield self
        finally:
            self._groups.reset(token)
            panel = Panel(
                Group(*group.entries),
                title=Text(title),
                border_style="bright_blue",
                expand=False,
            )
            if (parents := self._groups.get()):
                parents[-1].entries.append(panel)
            else:
                self.console.print(panel)

    def _write(self, level: str, message: str) -> None:
        line = Text.assemble(
            (f"{level:>7} ", f"bold {self._STYLES[level]}"),
            (message, ""),
        )
        if (groups := self._groups.get()):
            groups[-1].entries.append(line)
            return
        console = self.error_console if level == "ERROR" else self.console
        console.print(line)


@injectable
def provide_logger() -> LoggerPort:
    """Provide the terminal adapter for application-level logs."""
    return RichLogger()
