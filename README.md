# Workstation Provisioning

Declarative provisioning for an **Archcraft** workstation, written in Python with
zero runtime dependencies.

This project turns a collection of dotfiles into a reproducible, idempotent
provisioning tool: package manifests, safe backups, config deployment, symlinked
Neovim configuration and a host inspection command.

## What this repository demonstrates

- **Python orchestration** over shell scripts: explicit control flow, typed
  domain models, dependency injection and testable commands.
- **Declarative manifests as the single source of truth** for packages.
- **Adapter / Strategy pattern** for package managers (pacman and AUR helpers).
- **Pipeline pattern** with named, independently runnable steps.
- **Idempotent deployment** with timestamped backups before any mutation.
- **Symlink-based configuration management** from a single `config/` tree.
- **Safety first**: preflight checks, `--dry-run`, confirmation prompts, no
  `curl | sh`, no root execution.
- **Quality gates**: standard-library `unittest` suite, Ruff, mypy and CI.

## Project layout

```text
workstation-provisioning/
├── packages/                 # single source of truth for packages
│   ├── pacman.txt
│   └── aur.txt
├── src/workstation_provisioning/
│   ├── cli.py                # argparse facade
│   ├── pipeline.py           # steps and orchestration
│   ├── preflight.py          # host validation
│   ├── manifests.py          # manifest parsing and validation
│   ├── managers.py           # pacman / AUR adapters
│   ├── backup.py             # timestamped backups
│   ├── deploy.py             # file writes and symlinks
│   ├── models.py             # dataclasses and errors
│   └── paths.py              # project layout
├── config/                   # deployable payloads
│   ├── nvim/                 # LazyVim configuration
│   ├── xdg-desktop-portal/portals.conf
│   └── flameshot/flameshot.ini
├── docs/
│   ├── architecture.md
│   ├── post-install.md
│   └── adr/
└── tests/
```

## Requirements

- Archcraft (validated by the `preflight` step)
- Python 3.11 or newer
- `pacman` and `sudo`
- An AUR helper (`yay` or `paru`) when `packages/aur.txt` is not empty

No third-party Python packages are required at runtime.

## Usage

Run directly from the repository:

```bash
PYTHONPATH=src python3 -m workstation_provisioning <command> [options]
```

Or install the entry point (`workstation-provisioning`):

```bash
python3 -m pip install --user -e .
workstation-provisioning install --dry-run
```

### Commands

| Command | Purpose |
| --- | --- |
| `preflight` | Validate host, manifests and config payloads |
| `packages` | Install packages from the manifests via pacman and AUR |
| `prepare` | Create configuration directories |
| `deploy` | Prepare, back up and deploy configs and the Neovim symlink |
| `install` | Run `preflight`, `packages`, `prepare` and `deploy` |
| `doctor` | Inspect the current host against the manifests and payloads |

### Common options

- `--dry-run` — print the actions without modifying the system
- `--yes` — skip confirmation prompts
- `--only <step>` — run a single step with `install`
- `--verbose` — enable debug logging
- `--log-file <path>` — also write logs to a file

## Deployment targets

| Payload | Target |
| --- | --- |
| `config/xdg-desktop-portal/portals.conf` | `~/.config/xdg-desktop-portal/portals.conf` |
| `config/flameshot/flameshot.ini` | `~/.config/flameshot/flameshot.ini` |
| `config/nvim/` | `~/.config/nvim` (symlink) |

Existing files and directories are backed up with a `.bak-YYYYMMDD-HHMMSS`
suffix before being modified or replaced. Files with identical content are left
untouched.

## Development

```bash
make test        # python -m unittest
make lint        # ruff
make typecheck   # mypy
make check       # lint + typecheck + test
```

## Documentation

- [Architecture](docs/architecture.md)
- [Post-installation guide](docs/post-install.md)
- [Architecture Decision Records](docs/adr/)

## License

MIT. See [LICENSE](LICENSE).
