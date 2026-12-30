# ADR 0002: Symlink deployment with backup before mutation

## Status

Accepted

## Context

The repository contains a complete Neovim configuration, but the old installer
cloned the LazyVim starter instead of deploying the repository configuration.
Configuration files were also overwritten without a consistent backup strategy.

## Decision

The `config/` tree is the single source of truth. Deployment performs:

1. Direct file writes for small configuration payloads (`portals.conf`,
   `flameshot.ini`).
2. A direct symlink for the Neovim configuration
   (`~/.config/nvim` -> `config/nvim`).

Before any target is overwritten or moved aside, an existing target is backed up
with a `.bak-YYYYMMDD-HHMMSS` suffix. Writes are skipped when the content or
symlink target already matches.

## Consequences

- Edits in `config/nvim` take effect immediately in Neovim.
- Re-running deployment is idempotent.
- Pre-existing user configurations are preserved as timestamped backups.
- The standalone legacy `nvim/` directory is untouched and not used by the tool.
