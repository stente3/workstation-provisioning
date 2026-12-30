"""Filesystem layout of the provisioning project."""

from __future__ import annotations

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parents[1]
PACKAGES_DIR = PROJECT_ROOT / "packages"
CONFIG_DIR = PROJECT_ROOT / "config"
PREFERRED_AUR_HELPERS = ("yay", "paru")


def default_home() -> Path:
    """Return the user's home directory."""
    return Path.home()


def log_dir(home: Path) -> Path:
    """Return the directory used for provisioning logs."""
    return home / ".local" / "state" / "workstation-provisioning"
