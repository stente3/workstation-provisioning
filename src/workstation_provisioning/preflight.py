"""Host validation before provisioning mutates the system."""

from __future__ import annotations

import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from workstation_provisioning.manifests import load_manifest
from workstation_provisioning.models import PreflightError, ProvisionError

OS_RELEASE_PATH = Path("/etc/os-release")


@dataclass(frozen=True)
class Check:
    """Result of a single preflight check."""

    name: str
    ok: bool
    detail: str


@dataclass(frozen=True)
class PreflightReport:
    """Aggregated preflight checks."""

    checks: tuple[Check, ...]

    @property
    def ok(self) -> bool:
        return all(check.ok for check in self.checks)

    @property
    def failures(self) -> tuple[Check, ...]:
        return tuple(check for check in self.checks if not check.ok)


def parse_os_release(path: Path = OS_RELEASE_PATH) -> dict[str, str]:
    """Parse an os-release file into a key/value mapping."""
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def is_archcraft(os_release: dict[str, str]) -> bool:
    """Return True when the os-release data identifies Archcraft."""
    joined = " ".join(
        os_release.get(key, "") for key in ("NAME", "ID", "ID_LIKE", "PRETTY_NAME")
    ).lower()
    return "archcraft" in joined


def run_preflight(
    packages_dir: Path,
    config_dir: Path,
    *,
    os_release_path: Path = OS_RELEASE_PATH,
    euid: Callable[[], int] = os.geteuid,
    which: Callable[[str], str | None] = shutil.which,
) -> PreflightReport:
    """Run all preflight checks without mutating the system."""
    checks: list[Check] = []

    root = euid() == 0
    checks.append(
        Check("non-root", not root, "must not run as root" if root else "running as regular user")
    )

    os_release = parse_os_release(os_release_path)
    archcraft = is_archcraft(os_release)
    checks.append(
        Check(
            "archcraft",
            archcraft,
            "Archcraft detected" if archcraft else "this tool targets Archcraft workstations",
        )
    )

    pacman = which("pacman") is not None
    checks.append(Check("pacman", pacman, "pacman found" if pacman else "pacman not found"))

    sudo = which("sudo") is not None
    checks.append(Check("sudo", sudo, "sudo found" if sudo else "sudo not found"))

    try:
        manifest = load_manifest(packages_dir)
        manifests_ok = bool(manifest.pacman)
        detail = (
            f"{len(manifest.pacman)} pacman, {len(manifest.aur)} aur packages"
            if manifests_ok
            else "pacman manifest is empty"
        )
    except ProvisionError as exc:
        manifests_ok = False
        detail = str(exc)
    checks.append(Check("manifests", manifests_ok, detail))

    required_payloads = (
        config_dir / "nvim" / "init.lua",
        config_dir / "xdg-desktop-portal" / "portals.conf",
        config_dir / "flameshot" / "flameshot.ini",
    )
    missing = [str(path) for path in required_payloads if not path.exists()]
    checks.append(
        Check(
            "payloads",
            not missing,
            "all config payloads present" if not missing else f"missing: {', '.join(missing)}",
        )
    )

    return PreflightReport(checks=tuple(checks))


def ensure_preflight(report: PreflightReport) -> None:
    """Raise PreflightError when any check failed."""
    if report.ok:
        return
    details = "; ".join(f"{check.name}: {check.detail}" for check in report.failures)
    raise PreflightError(f"Preflight failed: {details}")
