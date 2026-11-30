"""Exercise course sync and auto-commit services against local Git repos."""

import shutil
import subprocess
import threading
from contextlib import nullcontext
from pathlib import Path

import pytest

from scripts.core.application.services.auto_commit import AutoCommitDaemon
from scripts.core.application.services.course_sync import CourseSyncService
from scripts.core.integrations.git.course_sync_repository import CourseSyncRepository
from scripts.core.integrations.git.repository import (
    GitCommandRunner,
    StudentWorkspace,
    WorkspaceLock,
)


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, text=True, capture_output=True
    ).stdout.strip()


def sync(course, student):
    runner = GitCommandRunner()
    with WorkspaceLock(student, runner):
        CourseSyncService(
            workspace=StudentWorkspace(runner), repository=CourseSyncRepository(runner),
            scheduled_sync_installer=NoScheduledSyncInstaller(),
            upstream_url=str(course), output=lambda _message: None,
        ).synchronize(student)


class NoScheduledSyncInstaller:
    def enable(self, _repo_dir):
        return None


@pytest.fixture
def repos(tmp_path, monkeypatch):
    course = tmp_path / "course"
    course.mkdir()
    git(course, "init", "-b", "main")
    git(course, "config", "user.name", "Test")
    git(course, "config", "user.email", "test@example.com")
    first = course / "exercises/week_01/practice.py"
    first.parent.mkdir(parents=True)
    first.write_text("# starter\n")
    git(course, "add", ".")
    git(course, "commit", "-m", "Week 01")
    student = tmp_path / "student"
    subprocess.run(
        ["git", "clone", "--depth", "1", "--single-branch", course.as_uri(), str(student)],
        check=True, capture_output=True,
    )
    git(student, "config", "user.name", "Student")
    git(student, "config", "user.email", "student@example.com")
    fork = tmp_path / "fork.git"
    subprocess.run(["git", "init", "--bare", str(fork)], check=True, capture_output=True)
    git(student, "remote", "set-url", "origin", str(fork))
    git(student, "remote", "add", "upstream", str(course))
    git(student, "config", "remote.upstream.fetch", "+refs/heads/workspace:refs/remotes/upstream/workspace")
    monkeypatch.setenv("COURSE_UPSTREAM_URL", str(course))
    return course, student, fork


def publish(course):
    (course / "exercises/week_01/practice.py").write_text("# revised starter\n")
    second = course / "exercises/week_02/challenge.py"
    second.parent.mkdir()
    second.write_text("# Week 02\n")
    git(course, "add", ".")
    git(course, "commit", "-m", "Publish Week 02")


def test_sync_delivers_new_week_preserves_answers_and_pushes_workspace(repos):
    course, student, fork = repos
    answer = student / "exercises/week_01/practice.py"
    answer.write_text("print(42)\n")
    publish(course)
    sync(course, student)
    assert git(student, "branch", "--show-current") == "workspace"
    assert answer.read_text() == "print(42)\n"
    assert (student / "exercises/week_02/challenge.py").is_file()
    assert git(student, "rev-parse", "main") == git(course, "rev-parse", "main")
    assert git(fork, "rev-parse", "workspace") == git(student, "rev-parse", "HEAD")
    assert "refs/heads/main" not in git(fork, "show-ref")
    before = git(student, "rev-parse", "HEAD")
    sync(course, student)
    assert git(student, "rev-parse", "HEAD") == before


def test_fetch_failure_stops_before_changing_main(repos):
    course, student, _ = repos
    before = git(student, "rev-parse", "main")
    course.rename(course.with_name("unavailable"))
    with pytest.raises(RuntimeError):
        sync(course, student)
    assert git(student, "rev-parse", "main") == before


def test_failed_backup_is_reported_after_local_update(repos):
    course, student, _ = repos
    publish(course)
    git(student, "remote", "set-url", "origin", str(student / "missing.git"))
    with pytest.raises(RuntimeError):
        sync(course, student)
    assert (student / "exercises/week_02/challenge.py").is_file()


def test_background_watcher_delivers_week_without_student_action(repos):
    course, student, _ = repos
    publish(course)
    source = Path(__file__).parents[1] / "scripts"
    scripts = student / "scripts"
    scripts.mkdir()
    shutil.copytree(source / "core", scripts / "core")
    shutil.copyfile(source / "sync_course.py", scripts / "sync_course.py")
    assert AutoCommitDaemon(student).synchronize_course()
    assert (student / "exercises/week_02/challenge.py").is_file()


def test_watcher_syncs_at_startup_and_retries(tmp_path):
    attempts = []
    times = iter([0, 0, 301, 301])
    sleeps = []

    def sleep(seconds):
        sleeps.append(seconds)
        if len(sleeps) == 2:
            raise KeyboardInterrupt

    class Workspace:
        def ensure_identity(self, repo_dir):
            pass

    daemon = AutoCommitDaemon(
        tmp_path, workspace=Workspace(),
        sync_command=lambda *args: attempts.append(args) or False,
        monotonic=lambda: next(times), sleep=sleep, output=lambda _message: None,
    )
    daemon.is_git_repo = lambda: True
    daemon.changed_files = list
    daemon.log = lambda *args: None
    with pytest.raises(KeyboardInterrupt):
        daemon.watch(False)
    assert len(attempts) == 2


def test_auto_commit_daemon_context_starts_and_stops_watcher(tmp_path):
    started = threading.Event()
    daemon = AutoCommitDaemon(
        tmp_path,
        workspace_lock=lambda *_args, **_kwargs: nullcontext(),
    )
    daemon.git.run = lambda *_args, **_kwargs: subprocess.CompletedProcess(
        args=[], returncode=0, stdout=".git\n", stderr=""
    )

    def watch(_verbose=False):
        started.set()
        daemon._stop_event.wait()

    daemon.watch = watch
    with daemon as active_daemon:
        assert active_daemon is daemon
        assert started.wait(timeout=1)
        assert daemon._thread is not None and daemon._thread.is_alive()

    assert daemon._stop_event.is_set()
    assert daemon._thread is not None and not daemon._thread.is_alive()


def test_auto_commit_daemon_commits_and_pushes_to_origin(repos):
    course, student, fork = repos
    git(student, "fetch", "--unshallow", str(course))
    git(student, "push", "origin", "main")
    git(student, "checkout", "-b", "workspace")
    (student / "exercises/week_01/practice.py").write_text("print('auto saved work')\n")
    daemon = AutoCommitDaemon(student, output=lambda _message: None)
    changed = daemon.changed_files()
    assert changed
    assert daemon.commit_changes(changed)
    assert git(student, "show", "HEAD:exercises/week_01/practice.py") == "print('auto saved work')"
    assert git(fork, "show", "workspace:exercises/week_01/practice.py") == "print('auto saved work')"


def test_auto_commit_switches_main_to_workspace_before_saving(repos):
    _course, student, _fork = repos
    answer = student / "exercises/week_01/practice.py"
    answer.write_text("print('saved on workspace')\n")
    daemon = AutoCommitDaemon(student, output=lambda _message: None)

    assert daemon.commit_changes(daemon.changed_files())
    assert git(student, "branch", "--show-current") == "workspace"
    assert git(student, "show", "HEAD:exercises/week_01/practice.py") == "print('saved on workspace')"


def test_auto_commit_does_not_save_on_main_when_workspace_switch_fails(repos):
    _course, student, _fork = repos
    answer = student / "exercises/week_01/practice.py"
    answer.write_text("print('keep this uncommitted')\n")
    before = git(student, "rev-parse", "HEAD")

    class UnavailableWorkspace:
        def switch_to_workspace(self, _repo_dir):
            raise RuntimeError("Unable to open the student workspace.")

    daemon = AutoCommitDaemon(
        student, workspace=UnavailableWorkspace(), output=lambda _message: None
    )

    assert not daemon.commit_changes(daemon.changed_files())
    assert git(student, "branch", "--show-current") == "main"
    assert git(student, "rev-parse", "HEAD") == before
    assert answer.read_text() == "print('keep this uncommitted')\n"


def test_sync_recovers_when_scripts_have_local_changes(repos):
    course, student, _ = repos
    script_in_course = course / "scripts/enable_fork_sync.py"
    script_in_course.parent.mkdir(parents=True, exist_ok=True)
    script_in_course.write_text("# upstream version 1\n")
    git(course, "add", ".")
    git(course, "commit", "-m", "Add script to course")
    sync(course, student)
    script_in_course.write_text("# upstream version 2\n")
    git(course, "add", ".")
    git(course, "commit", "-m", "Update script in course")
    script_in_student = student / "scripts/enable_fork_sync.py"
    script_in_student.parent.mkdir(parents=True, exist_ok=True)
    script_in_student.write_text("# student modified locally\n")
    sync(course, student)
    assert script_in_student.read_text() == "# upstream version 2\n"
