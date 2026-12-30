"""Deploy configuration payloads and symlinks into the user's home."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

from workstation_provisioning.backup import BackupManager
from workstation_provisioning.models import ProvisionError


@dataclass(frozen=True)
class DeployTarget:
    """A config payload to deploy into a target path."""

    source: Path
    target: Path
    kind: str  # "file" or "symlink"


def deploy_targets(home: Path, config_dir: Path) -> tuple[DeployTarget, ...]:
    """Return the ordered list of deployment targets."""
    return (
        DeployTarget(
            source=config_dir / "xdg-desktop-portal" / "portals.conf",
            target=home / ".config" / "xdg-desktop-portal" / "portals.conf",
            kind="file",
        ),
        DeployTarget(
            source=config_dir / "flameshot" / "flameshot.ini",
            target=home / ".config" / "flameshot" / "flameshot.ini",
            kind="file",
        ),
        DeployTarget(
            source=config_dir / "nvim",
            target=home / ".config" / "nvim",
            kind="symlink",
        ),
    )


class Deployer:
    """Apply deployment targets idempotently, backing up before mutating."""

    def __init__(
        self,
        backup: BackupManager,
        dry_run: bool = False,
        logger: logging.Logger | None = None,
    ):
        self.backup = backup
        self.dry_run = dry_run
        self.logger = logger or logging.getLogger("workstation_provisioning")

    def deploy(self, targets: tuple[DeployTarget, ...]) -> None:
        """Deploy every target."""
        for target in targets:
            if not target.source.exists():
                raise ProvisionError(f"Missing config payload: {target.source}")
            if target.kind == "file":
                self.deploy_file(target.source, target.target)
            elif target.kind == "symlink":
                self.deploy_symlink(target.source, target.target)
            else:
                raise ProvisionError(f"Unknown deploy kind: {target.kind!r}")

    def deploy_file(self, source: Path, target: Path) -> None:
        """Write a file payload, skipping it when the content is identical."""
        content = source.read_text(encoding="utf-8")
        if target.is_file() and not target.is_symlink():
            if target.read_text(encoding="utf-8") == content:
                self.logger.info("up to date: %s", target)
                return

        self.backup.prepare_file(target)
        if self.dry_run:
            self.logger.info("[dry-run] would write %s -> %s", source, target)
            return

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        self.logger.info("wrote: %s", target)

    def deploy_symlink(self, source: Path, target: Path) -> None:
        """Create a symlink to a config directory."""
        resolved_source = source.resolve()
        if target.is_symlink():
            try:
                if target.resolve() == resolved_source:
                    self.logger.info("up to date: %s -> %s", target, resolved_source)
                    return
            except OSError:
                pass

        if target.exists() or target.is_symlink():
            self.backup.move_to_backup(target)

        if self.dry_run:
            self.logger.info("[dry-run] would symlink %s -> %s", target, resolved_source)
            return

        target.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(resolved_source, target, target_is_directory=resolved_source.is_dir())
        self.logger.info("symlinked: %s -> %s", target, resolved_source)
