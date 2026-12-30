"""Package manager adapters (pacman and AUR helpers)."""

from __future__ import annotations

import logging
import shutil
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from workstation_provisioning.models import PreflightError, ProvisionError
from workstation_provisioning.paths import PREFERRED_AUR_HELPERS

LOGGER_NAME = "workstation_provisioning"


@dataclass
class CommandResult:
    """Captured output of a command."""

    returncode: int
    stdout: str
    stderr: str


class CommandRunner:
    """Thin wrapper around subprocess for testability."""

    def run(self, argv: Sequence[str]) -> int:
        return subprocess.run(list(argv), check=False).returncode

    def capture(self, argv: Sequence[str]) -> CommandResult:
        completed = subprocess.run(
            list(argv),
            check=False,
            capture_output=True,
            text=True,
        )
        return CommandResult(
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )


def detect_aur_helper(
    which: Callable[[str], str | None] = shutil.which,
    preferred: Sequence[str] = PREFERRED_AUR_HELPERS,
) -> str | None:
    """Return the first available AUR helper."""
    for helper in preferred:
        if which(helper):
            return helper
    return None


class PackageManager:
    """Base adapter for a package source."""

    name = "base"

    def __init__(
        self,
        runner: CommandRunner,
        dry_run: bool = False,
        logger: logging.Logger | None = None,
    ):
        self.runner = runner
        self.dry_run = dry_run
        self.logger = logger or logging.getLogger(LOGGER_NAME)

    def build_command(self, packages: Sequence[str]) -> list[str]:
        raise NotImplementedError

    def install(self, packages: Sequence[str]) -> None:
        if not packages:
            self.logger.info("%s: nothing to install", self.name)
            return
        argv = self.build_command(packages)
        self.logger.info("%s: %s", self.name, " ".join(argv))
        if self.dry_run:
            return
        code = self.runner.run(argv)
        if code != 0:
            raise ProvisionError(f"{self.name} failed with exit code {code}")


class PacmanManager(PackageManager):
    """Install official packages through pacman with sudo."""

    name = "pacman"

    def build_command(self, packages: Sequence[str]) -> list[str]:
        return ["sudo", "pacman", "-S", "--needed", "--noconfirm", *packages]

    def installed_packages(self) -> set[str]:
        result = self.runner.capture(["pacman", "-Qq"])
        if result.returncode != 0:
            return set()
        return set(result.stdout.split())


class AurManager(PackageManager):
    """Install AUR packages through yay or paru."""

    name = "aur"

    def __init__(
        self,
        runner: CommandRunner,
        helper: str,
        dry_run: bool = False,
        logger: logging.Logger | None = None,
    ):
        super().__init__(runner, dry_run=dry_run, logger=logger)
        self.helper = helper

    def build_command(self, packages: Sequence[str]) -> list[str]:
        return [self.helper, "-S", "--needed", "--noconfirm", *packages]

    def installed_packages(self) -> set[str]:
        result = self.runner.capture([self.helper, "-Qq"])
        if result.returncode != 0:
            return set()
        return set(result.stdout.split())


def resolve_aur_helper(
    which: Callable[[str], str | None] = shutil.which,
    preferred: Sequence[str] = PREFERRED_AUR_HELPERS,
) -> str:
    """Return the available AUR helper or fail loudly."""
    helper = detect_aur_helper(which=which, preferred=preferred)
    if helper is None:
        expected = " or ".join(preferred)
        raise PreflightError(
            f"No AUR helper found ({expected}). Install one before running the packages step."
        )
    return helper
