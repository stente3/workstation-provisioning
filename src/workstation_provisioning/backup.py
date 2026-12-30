"""Timestamped backups and directory preparation."""

from __future__ import annotations

import logging
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

from workstation_provisioning.models import BackupError, BackupRecord

STAMP_RE = re.compile(r"^\d{8}-\d{6}$")


def generate_stamp() -> str:
    """Return the current time formatted as YYYYMMDD-HHMMSS."""
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def validate_stamp(stamp: str) -> str:
    """Validate a backup timestamp string."""
    if not STAMP_RE.match(stamp):
        raise BackupError(f"Invalid timestamp: {stamp!r} (expected YYYYMMDD-HHMMSS)")
    return stamp


class BackupManager:
    """Create backups of existing paths before they are modified."""

    def __init__(self, stamp: str, dry_run: bool = False, logger: logging.Logger | None = None):
        self.stamp = validate_stamp(stamp)
        self.dry_run = dry_run
        self.logger = logger or logging.getLogger("workstation_provisioning")

    def backup_path(self, path: Path) -> Path:
        """Return the backup path used for a given target path."""
        return path.with_name(f"{path.name}.bak-{self.stamp}")

    def prepare_file(self, path: Path) -> BackupRecord:
        """Ensure parent directories exist and back up an existing file."""
        if path.exists() and path.is_dir() and not path.is_symlink():
            raise BackupError(f"Expected a file but found a directory: {path}")

        parent = path.parent
        if not parent.exists():
            if self.dry_run:
                self.logger.info("[dry-run] would create directory: %s", parent)
            else:
                parent.mkdir(parents=True, exist_ok=True)

        if not (path.exists() or path.is_symlink()):
            return BackupRecord(path=path, backup=None, status="absent")

        backup = self.backup_path(path)
        if backup.exists() or backup.is_symlink():
            raise BackupError(f"Backup already exists: {backup}")

        if self.dry_run:
            self.logger.info("[dry-run] would back up %s -> %s", path, backup)
            return BackupRecord(path=path, backup=backup, status="would-backup")

        self._copy(path, backup)
        return BackupRecord(path=path, backup=backup, status="backed-up")

    def move_to_backup(self, path: Path) -> BackupRecord:
        """Move an existing path aside into its backup location."""
        if not (path.exists() or path.is_symlink()):
            return BackupRecord(path=path, backup=None, status="absent")

        backup = self.backup_path(path)
        if backup.exists() or backup.is_symlink():
            raise BackupError(f"Backup already exists: {backup}")

        if self.dry_run:
            self.logger.info("[dry-run] would move %s -> %s", path, backup)
            return BackupRecord(path=path, backup=backup, status="would-move")

        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(backup))
        return BackupRecord(path=path, backup=backup, status="moved")

    @staticmethod
    def _copy(path: Path, backup: Path) -> None:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if path.is_symlink():
            os.symlink(os.readlink(path), backup)
        elif path.is_dir():
            shutil.copytree(path, backup, symlinks=True)
        else:
            shutil.copy2(path, backup)
