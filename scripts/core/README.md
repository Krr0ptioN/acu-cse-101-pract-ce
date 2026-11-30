# Automation core

The command-line files in `scripts/` are composition roots. They parse arguments,
construct adapters, inject them into application services, and report exit codes.

```text
core/
├── domain/                 Stable course concepts and validation rules
├── application/
│   ├── config.py             Shared use-case defaults
│   └── services/             Submission, grading, review, and sync workflows
└── integrations/
    ├── github/               GitHub ports, commands, runner, and repository
    ├── git/                  Git ports, sync commands, repository, workspace
    └── process/              Process ports and pytest/CLI adapters
```

Each external integration keeps its port, runner, and adapter in one package.
Application services import only the ports they use. The scripts wire those
ports to the adapters. GitHub operations go through `GitHubRepository`, which
maps application-facing operations to transport calls on `GitHubRunner`; the
runner owns API and CLI I/O, authentication, and transport fallbacks. Local Git
synchronization uses `CourseSyncRepository`, which composes focused commands for
fetch, merge, recovery, and backup. `StudentWorkspace` owns local workspace
preparation, including upstream remote configuration.

`setup.py` is the composition root. It gives Wireup the application and
integration packages plus runtime configuration; decorated services, adapters,
and port bindings are declared beside the components they provide. Entry points
use shared Git/GitHub setup helpers, then resolve the requested workflow from
the container. The container is closed at the end of each command.
