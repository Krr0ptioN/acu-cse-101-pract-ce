"""Console logger formatting and scoped log grouping."""

from io import StringIO

from rich.console import Console

from scripts.core.integrations.console.logger import RichLogger


def test_logger_formats_severity_levels_and_routes_errors_to_error_console():
    stdout = StringIO()
    stderr = StringIO()
    logger = RichLogger(
        console=Console(file=stdout, force_terminal=True, width=80),
        error_console=Console(file=stderr, force_terminal=True, width=80),
    )

    logger.info("starting")
    logger.success("finished")
    logger.warning("retry later")
    logger.error("failed")

    assert "INFO" in stdout.getvalue()
    assert "SUCCESS" in stdout.getvalue()
    assert "WARNING" in stdout.getvalue()
    assert "\x1b[" in stdout.getvalue()
    assert "ERROR" in stderr.getvalue()
    assert "failed" in stderr.getvalue()


def test_group_buffers_logs_until_exit_and_renders_a_panel():
    output = StringIO()
    console = Console(file=output, width=80)
    logger = RichLogger(console=console, error_console=console)

    with logger.group("PR #42: Week 3 submission"):
        logger.info("Author: ada | Base: ada")
        logger.warning("Actions are still running")
        assert output.getvalue() == ""

    rendered = output.getvalue()
    assert "PR #42: Week 3 submission" in rendered
    assert "Author: ada | Base: ada" in rendered
    assert "Actions are still running" in rendered
    assert "╭" in rendered


def test_nested_groups_render_inside_the_parent_group():
    output = StringIO()
    console = Console(file=output, width=80)
    logger = RichLogger(console=console, error_console=console)

    with logger.group("Review batch"):
        logger.info("Found 1 pull request")
        with logger.group("PR #42"):
            logger.success("Grading passed")

    rendered = output.getvalue()
    assert rendered.index("Review batch") < rendered.index("PR #42")
    assert "Grading passed" in rendered
