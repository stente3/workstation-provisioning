# Architecture

This document describes how `workstation-provisioning` is organized and why the
main boundaries exist.

## Boundary: Python orchestrates, configs stay native

Python owns everything procedural:

- host validation
- package installation
- backups
- file deployment and symlinking
- logging, confirmation and dry-run behavior

Configuration payloads stay in their native formats under `config/` and data
lives in `packages/*.txt`. Rewriting INI or Lua files in Python would add a
translation layer without providing any benefit, so the tool treats them as
opaque payloads.

## Components

| Module | Responsibility |
| --- | --- |
| `cli.py` | Parse arguments, configure logging, confirm mutations, map errors to exit codes |
| `pipeline.py` | Define named steps, orchestrate execution, produce the `doctor` report |
| `preflight.py` | Validate non-root, Archcraft, pacman, sudo, manifests and payloads |
| `manifests.py` | Parse and validate package lists (comments, blanks, duplicates, names) |
| `managers.py` | Package manager adapters and the subprocess runner |
| `backup.py` | Timestamped backups and backup path validation |
| `deploy.py` | Deployment targets, idempotent file writes and symlink creation |
| `models.py` | Shared dataclasses and exception hierarchy |
| `paths.py` | Project layout and preferred AUR helpers |

## Data flow

```text
cli
 └─ pipeline.run_steps
     ├─ preflight : preflight.run_preflight -> PreflightReport
     ├─ packages  : manifests.load_manifest -> PacmanManager / AurManager
     ├─ prepare   : deploy.deploy_targets -> mkdir parents
     └─ deploy    : BackupManager + Deployer -> files and symlink
```

Each step is a `Step` dataclass wrapping a zero-argument callable. The CLI can
run the full pipeline or any individual step, which keeps the same logic
reachable from `install`, `--only <step>` and standalone subcommands.

## Design patterns

- **Facade**: `cli.main` exposes a small surface over the pipeline.
- **Pipeline**: ordered `Step` objects with names, descriptions and callables.
- **Adapter / Strategy**: `PackageManager`, `PacmanManager` and `AurManager`
  share a `build_command` / `install` contract. AUR helpers are resolved at
  runtime from `yay` or `paru`.
- **Dependency injection**: `Environment` carries the home directory, project
  paths, `CommandRunner`, logger and timestamp. Tests install fake runners and
  temporary homes without touching the real system.
- **Repository / Manifest**: package text files are parsed into a validated
  immutable `Manifest`.

## Idempotency and safety

- `pacman` and AUR installs use `--needed`; already installed packages are
  skipped by the package manager.
- Deploying a file with identical content is a no-op.
- Deploying an already correct symlink is a no-op.
- Any existing target is backed up before being overwritten or moved aside.
- `--dry-run` threads through every mutating operation.
- `preflight` fails before mutation when the host is unsupported.
- The AUR helper is resolved before any package installation so a missing
  helper cannot leave a half-applied package step.

## Package step behavior

Official packages are installed first with:

```text
sudo pacman -S --needed --noconfirm <packages...>
```

AUR packages are installed with the detected helper:

```text
<yay|paru> -S --needed --noconfirm <packages...>
```

A full system upgrade is intentionally not part of provisioning; it stays a
deliberate manual action.

## Neovim configuration

`config/nvim` is a LazyVim configuration deployed as a symlink to
`~/.config/nvim`. It is the source of truth; the tool never clones a starter
template over it. See the ADRs for deployment and orchestration decisions.
