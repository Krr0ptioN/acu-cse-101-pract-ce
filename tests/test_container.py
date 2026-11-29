"""Wireup composes workflow services from the GitHub and Git adapters."""

from scripts.core.application.preflight import GitHubAuthenticationGuard
from scripts.core.application.services.auto_commit import AutoCommitDaemon
from scripts.core.application.services.course_automation import CourseAutomationService
from scripts.core.application.services.course_sync import CourseSyncService
from scripts.core.application.services.fork_workflow import ForkWorkflowInstaller
from scripts.core.application.services.grading import GradingContextResolver
from scripts.core.application.services.review import PullRequestReviewService
from scripts.core.application.services.submission import SubmissionWorkflow
from scripts.core.integrations.git.ports import (
    CourseSyncRepositoryPort,
    LocalGitRepositoryPort,
)
from scripts.core.integrations.git.repository import (
    GitCommandRunner,
    StudentWorkspace,
    WorkspaceLock,
)
from scripts.core.setup import setup_container, setup_git, setup_github


def test_wireup_resolves_workflows_and_shares_github_adapters(tmp_path):
    with setup_container(
        tmp_path,
        github_token="course-token",
        course_sync_token="fork-token",
        pull_request_repository="teacher/course",
    ) as container:
        git = setup_git(container)
        github = setup_github(container)
        submission = container.get(SubmissionWorkflow)
        course_sync = container.get(CourseSyncService)
        course_automation = container.get(CourseAutomationService)
        review = container.get(PullRequestReviewService)
        container.get(ForkWorkflowInstaller)
        container.get(GradingContextResolver)
        daemon = container.get(AutoCommitDaemon)

        assert submission.service.git is git.runner
        assert course_sync.workspace is git.workspace
        assert course_automation.synchronizer.git is git.runner
        assert daemon.git is git.runner
        assert daemon.workspace is git.workspace
        assert course_sync.workspace is container.get(StudentWorkspace)
        assert course_sync.repository is container.get(CourseSyncRepositoryPort)
        assert course_automation.api is github
        assert course_automation.fork_api.runner.token == "fork-token"
        assert review.api is github
        assert submission.auth_guard is container.get(GitHubAuthenticationGuard)
        assert github.runner.token == "course-token"


def test_wireup_resolves_repository_ports_and_lock_factory(tmp_path):
    with setup_container(tmp_path) as container:
        git = setup_git(container)
        course_automation = container.get(CourseAutomationService)

        assert isinstance(git.runner, GitCommandRunner)
        assert isinstance(container.get(LocalGitRepositoryPort), GitCommandRunner)
        assert isinstance(git.lock_factory(tmp_path, git.runner), WorkspaceLock)
        assert course_automation.fork_api is None
