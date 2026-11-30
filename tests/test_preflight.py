"""Startup guards stop workflows before they trigger external work."""

import pytest

from scripts.core.application.preflight import (
    EnvironmentGuard,
    EnvironmentPreflightError,
    GitHubAuthenticationGuard,
    GitHubAuthenticationRequired,
    requires_environment,
)


def test_environment_guard_returns_required_values():
    guard = EnvironmentGuard({"GH_TOKEN": "token", "PR_NUMBER": "7"})

    assert guard.require("GH_TOKEN", "PR_NUMBER") == {
        "GH_TOKEN": "token",
        "PR_NUMBER": "7",
    }


def test_environment_guard_reports_all_missing_or_empty_values():
    guard = EnvironmentGuard({"GH_TOKEN": "  "})

    with pytest.raises(EnvironmentPreflightError, match="PR_NUMBER, GITHUB_OUTPUT"):
        guard.require("GH_TOKEN", "PR_NUMBER", "GITHUB_OUTPUT")


def test_environment_decorator_rejects_before_entrypoint_work(monkeypatch, capsys):
    monkeypatch.delenv("HEAD_REF", raising=False)
    events = []

    @requires_environment("HEAD_REF")
    def command():
        events.append("started")
        return 0

    assert command() == 1
    assert events == []
    assert "HEAD_REF" in capsys.readouterr().err


def test_github_authentication_guard_requires_a_token():
    class GitHub:
        def auth_token(self):
            return "token"

    GitHubAuthenticationGuard(GitHub()).require("auth needed")

    class AnonymousGitHub:
        def auth_token(self):
            return None

    with pytest.raises(GitHubAuthenticationRequired, match="auth needed"):
        GitHubAuthenticationGuard(AnonymousGitHub()).require("auth needed")
