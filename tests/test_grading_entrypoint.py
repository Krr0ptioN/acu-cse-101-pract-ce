"""The unified grading command checks prerequisites before doing work."""

import sys

from scripts import grading, grading_context, prepare_grading


def test_legacy_prepare_grading_entrypoint_delegates_to_current_implementation(monkeypatch):
    calls = []
    monkeypatch.setattr(prepare_grading, "prepare_submission", lambda args: calls.append(args) or 0)

    assert prepare_grading.main() == 0
    assert calls == [None]


def test_legacy_grading_context_entrypoint_delegates_to_current_implementation(monkeypatch):
    calls = []
    monkeypatch.setattr(grading_context, "resolve_submission", lambda args: calls.append(args) or 0)

    assert grading_context.main() == 0
    assert calls == [None]


def test_prepare_command_checks_head_ref_before_preparing(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["grading.py", "prepare"])
    monkeypatch.delenv("HEAD_REF", raising=False)

    def fail_preparation(*_args):
        raise AssertionError("preparation started")

    monkeypatch.setattr(
        grading.SubmissionPreparer, "prepare", fail_preparation
    )

    assert grading.main() == 1
    assert "HEAD_REF" in capsys.readouterr().err


def test_resolve_command_checks_environment_before_container_setup(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["grading.py", "resolve"])
    for name in ("GH_TOKEN", "PR_NUMBER", "GITHUB_OUTPUT"):
        monkeypatch.delenv(name, raising=False)

    def fail_container(*_args, **_kwargs):
        raise AssertionError("container started")

    monkeypatch.setattr(
        grading, "setup_container", fail_container
    )

    assert grading.main() == 1
    error = capsys.readouterr().err
    assert all(name in error for name in ("GH_TOKEN", "PR_NUMBER", "GITHUB_OUTPUT"))
