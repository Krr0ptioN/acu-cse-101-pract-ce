"""Interpret fork payloads from GitHub's REST and CLI response shapes."""

from scripts.core.integrations.github.repository_metadata import (
    GitHubRepositoryMetadata,
)


def test_fork_status_supports_rest_and_cli_field_names():
    assert GitHubRepositoryMetadata({"fork": True}).is_fork
    assert GitHubRepositoryMetadata({"isFork": True}).is_fork
    assert not GitHubRepositoryMetadata({"fork": False}).is_fork


def test_parent_matches_full_name_or_owner_and_name_case_insensitively():
    rest_response = {"parent": {"full_name": "Course/101"}}
    cli_response = {"parent": {"owner": {"login": "Course"}, "name": "101"}}

    assert GitHubRepositoryMetadata(rest_response).has_parent("course/101")
    assert GitHubRepositoryMetadata(cli_response).has_parent("course/101")
    assert not GitHubRepositoryMetadata({}).has_parent("course/101")
