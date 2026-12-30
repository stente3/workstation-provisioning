"""Load and validate package manifests."""

from __future__ import annotations

import re
from pathlib import Path

from workstation_provisioning.models import Manifest, ManifestError

# Valid Arch package names: letters, digits and @ . _ + -
PACKAGE_NAME_RE = re.compile(r"^[A-Za-z0-9@._+-]+$")


def parse_manifest(path: Path) -> tuple[str, ...]:
    """Parse a package manifest file, ignoring blanks and comments."""
    if not path.is_file():
        raise ManifestError(f"Manifest not found: {path}")

    packages: list[str] = []
    seen: set[str] = set()
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if not PACKAGE_NAME_RE.match(line):
            raise ManifestError(f"{path}:{lineno}: invalid package name: {line!r}")
        if line in seen:
            raise ManifestError(f"{path}:{lineno}: duplicate package: {line!r}")
        seen.add(line)
        packages.append(line)

    return tuple(packages)


def load_manifest(packages_dir: Path) -> Manifest:
    """Load the pacman and AUR manifests from a directory."""
    return Manifest(
        pacman=parse_manifest(packages_dir / "pacman.txt"),
        aur=parse_manifest(packages_dir / "aur.txt"),
    )
