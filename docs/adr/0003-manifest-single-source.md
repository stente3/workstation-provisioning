# ADR 0003: Package manifests as a single source of truth

## Status

Accepted

## Context

The package list was duplicated between the installer script and the
installation Markdown file. The copies had already diverged, and one of them
contained an invalid package name and an unsafe `curl | sh` installer.

## Decision

Declare packages in two text manifests:

- `packages/pacman.txt` for official repositories
- `packages/aur.txt` for AUR packages

Each line is a package name; blank lines and `#` comments are ignored. The
loader rejects invalid names and duplicates. Documentation references the
manifests instead of repeating the package list.

## Consequences

- Adding a package is a one-line edit in one file.
- Invalid or duplicated entries fail fast with file and line information.
- Tests can assert the manifests are well-formed.
- Previewing the resulting install commands is straightforward.
