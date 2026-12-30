"""Domain models and exceptions shared across the provisioning pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


class ProvisionError(Exception):
    """Base error for failures during provisioning."""


class PreflightError(ProvisionError):
    """Raised when the host does not satisfy provisioning requirements."""


class ManifestError(ProvisionError):
    """Raised when a package manifest is missing or malformed."""


class BackupError(ProvisionError):
    """Raised when a backup cannot be created safely."""


@dataclass(frozen=True)
class Manifest:
    """Packages loaded from the manifest files."""

    pacman: tuple[str, ...]
    aur: tuple[str, ...]


@dataclass(frozen=True)
class BackupRecord:
    """Outcome of preparing a path before writing to it."""

    path: Path
    backup: Path | None
    status: str


@dataclass
class StepResult:
    """Outcome of a single pipeline step."""

    name: str
    ok: bool
    messages: list[str] = field(default_factory=list)


@dataclass
class Context:
    """Dependencies injected into pipeline steps."""

    home: Path
    dry_run: bool = False
    stamp: str = ""
    verbose: bool = False
