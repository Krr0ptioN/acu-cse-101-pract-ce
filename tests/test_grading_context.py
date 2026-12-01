"""Tests for the standalone legacy grading-context resolver."""

import json

from scripts import grading_context


def _pull_request(**overrides):
    pull_request = {
        "number": 324,
        "user": {"login": "sevvalkandeniz"},
        "base": {"ref": "sevvalkandeniz"},
        "head": {
            "ref": "submit/week_11_classes_functions",
            "sha": "a" * 40,
            "repo": {
                "full_name": "sevvalkandeniz/acu-cse-101-pract-ce",
                "fork": True,
                "owner": {"login": "sevvalkandeniz"},
            },
        },
    }
    pull_request.update(overrides)
    return pull_request


class _Response:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


def test_legacy_resolver_runs_without_application_dependencies(monkeypatch, tmp_path):
    output = tmp_path / "github-output"
    output.write_text("", encoding="utf-8")
    monkeypatch.setenv("GH_TOKEN", "test-token")
    monkeypatch.setenv("PR_NUMBER", "324")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    def open_url(request, timeout):
        assert request.full_url.endswith("/pulls/324")
        assert request.get_header("Authorization") == "Bearer test-token"
        assert timeout == 30
        return _Response(_pull_request())

    monkeypatch.setattr(grading_context.urllib.request, "urlopen", open_url)

    assert grading_context.main() == 0
    assert output.read_text(encoding="utf-8").splitlines() == [
        "head_repo=sevvalkandeniz/acu-cse-101-pract-ce",
        f"head_sha={'a' * 40}",
        "head_ref=submit/week_11_classes_functions",
        "pull_number=324",
    ]


def test_legacy_resolver_rejects_a_submission_to_another_branch(monkeypatch, tmp_path, capsys):
    output = tmp_path / "github-output"
    monkeypatch.setenv("GH_TOKEN", "test-token")
    monkeypatch.setenv("PR_NUMBER", "324")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    pull_request = _pull_request()
    pull_request["base"]["ref"] = "main"
    monkeypatch.setattr(
        grading_context.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: _Response(pull_request),
    )

    assert grading_context.main() == 1
    assert "must target its fork owner's username branch" in capsys.readouterr().err
    assert not output.exists()


def test_legacy_resolver_requires_environment_before_request(monkeypatch, capsys):
    for name in ("GH_TOKEN", "PR_NUMBER", "GITHUB_OUTPUT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(
        grading_context.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("unexpected request")),
    )

    assert grading_context.main() == 1
    assert "GH_TOKEN, PR_NUMBER, GITHUB_OUTPUT" in capsys.readouterr().err
