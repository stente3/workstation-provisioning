"""Provisioning steps and pipeline orchestration."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from workstation_provisioning.backup import BackupManager
from workstation_provisioning.deploy import DeployTarget, Deployer, deploy_targets
from workstation_provisioning.managers import (
    AurManager,
    CommandRunner,
    PacmanManager,
    detect_aur_helper,
    resolve_aur_helper,
)
from workstation_provisioning.manifests import load_manifest
from workstation_provisioning.models import PreflightError, ProvisionError
from workstation_provisioning.preflight import PreflightReport, ensure_preflight, run_preflight


@dataclass(frozen=True)
class Step:
    """A named pipeline step."""

    name: str
    description: str
    run: Callable[[], None]


@dataclass(frozen=True)
class Environment:
    """Shared dependencies for pipeline steps."""

    home: Path
    packages_dir: Path
    config_dir: Path
    runner: CommandRunner
    logger: logging.Logger
    stamp: str
    dry_run: bool = False


def targets_for(env: Environment) -> tuple[DeployTarget, ...]:
    """Return deployment targets for the environment."""
    return deploy_targets(env.home, env.config_dir)


def step_preflight(env: Environment) -> Callable[[], None]:
    def run() -> None:
        report = run_preflight(env.packages_dir, env.config_dir)
        for check in report.checks:
            status = "ok" if check.ok else "FAIL"
            env.logger.info("preflight [%s] %s: %s", status, check.name, check.detail)
        ensure_preflight(report)

    return run


def step_packages(env: Environment) -> Callable[[], None]:
    def run() -> None:
        manifest = load_manifest(env.packages_dir)
        pacman = PacmanManager(env.runner, dry_run=env.dry_run, logger=env.logger)
        aur_helper = resolve_aur_helper() if manifest.aur else None
        aur = (
            AurManager(env.runner, aur_helper, dry_run=env.dry_run, logger=env.logger)
            if aur_helper
            else None
        )

        pacman.install(manifest.pacman)
        if aur is not None:
            aur.install(manifest.aur)

    return run


def step_prepare(env: Environment) -> Callable[[], None]:
    def run() -> None:
        for target in targets_for(env):
            if target.kind == "file" and target.target.exists() and target.target.is_dir():
                raise ProvisionError(
                    f"Expected a file but found a directory: {target.target}"
                )
            parent = target.target.parent
            if not parent.exists():
                if env.dry_run:
                    env.logger.info("[dry-run] would create directory: %s", parent)
                else:
                    parent.mkdir(parents=True, exist_ok=True)
                    env.logger.info("directory ready: %s", parent)

    return run


def step_deploy(env: Environment) -> Callable[[], None]:
    def run() -> None:
        backup = BackupManager(env.stamp, dry_run=env.dry_run, logger=env.logger)
        deployer = Deployer(backup, dry_run=env.dry_run, logger=env.logger)
        deployer.deploy(targets_for(env))

    return run


def doctor_report(env: Environment) -> tuple[tuple[str, bool, str], ...]:
    """Inspect the host state without mutating it."""
    checks: list[tuple[str, bool, str]] = []

    report = run_preflight(env.packages_dir, env.config_dir)
    for check in report.checks:
        checks.append((f"preflight.{check.name}", check.ok, check.detail))

    manifest = load_manifest(env.packages_dir)
    helper = detect_aur_helper()
    checks.append(
        (
            "aur-helper",
            helper is not None,
            f"using {helper}" if helper else "no AUR helper found (yay/paru)",
        )
    )

    pacman = PacmanManager(env.runner, logger=env.logger)
    installed = pacman.installed_packages()
    missing_pacman = [pkg for pkg in manifest.pacman if pkg not in installed]
    checks.append(
        (
            "packages.pacman",
            not missing_pacman,
            "all installed" if not missing_pacman else f"missing: {', '.join(missing_pacman)}",
        )
    )

    if helper is not None:
        aur = AurManager(env.runner, helper, logger=env.logger)
        installed_aur = aur.installed_packages()
        missing_aur = [pkg for pkg in manifest.aur if pkg not in installed_aur]
        checks.append(
            (
                "packages.aur",
                not missing_aur,
                "all installed" if not missing_aur else f"missing: {', '.join(missing_aur)}",
            )
        )
    else:
        checks.append(("packages.aur", not manifest.aur, "cannot verify without an AUR helper"))

    for target in targets_for(env):
        if target.kind == "symlink":
            correct = target.target.is_symlink() and target.target.resolve() == target.source.resolve()
            checks.append(
                (
                    f"config.{target.target.name}",
                    correct,
                    f"symlink ok: {target.target} -> {target.source.resolve()}"
                    if correct
                    else f"expected symlink: {target.target} -> {target.source.resolve()}",
                )
            )
        else:
            current = (
                target.target.read_text(encoding="utf-8")
                if target.target.is_file()
                else None
            )
            expected = (
                target.source.read_text(encoding="utf-8") if target.source.is_file() else None
            )
            exists = current == expected and expected is not None
            checks.append(
                (
                    f"config.{target.target.name}",
                    exists,
                    f"up to date: {target.target}" if exists else f"not deployed: {target.target}",
                )
            )

    return tuple(checks)


def build_steps(env: Environment) -> dict[str, Step]:
    """Build the available pipeline steps keyed by name."""
    return {
        "preflight": Step("preflight", "Validate the host", step_preflight(env)),
        "packages": Step("packages", "Install pacman and AUR packages", step_packages(env)),
        "prepare": Step("prepare", "Create configuration directories", step_prepare(env)),
        "deploy": Step("deploy", "Deploy configurations and symlinks", step_deploy(env)),
    }


def run_steps(env: Environment, names: Sequence[str]) -> None:
    """Run the requested steps in order."""
    steps = build_steps(env)
    unknown = [name for name in names if name not in steps]
    if unknown:
        raise ProvisionError(f"Unknown steps: {', '.join(unknown)}")
    for name in names:
        step = steps[name]
        env.logger.info("==> %s: %s", step.name, step.description)
        step.run()


def default_steps(only: str | None) -> list[str]:
    """Resolve the step list for the install command."""
    full = ["preflight", "packages", "prepare", "deploy"]
    if only is None:
        return full
    if only not in full:
        raise ProvisionError(f"Unknown step for --only: {only} (choose from {', '.join(full)})")
    return [only]


__all__ = [
    "Environment",
    "PreflightReport",
    "PreflightError",
    "Step",
    "build_steps",
    "default_steps",
    "doctor_report",
    "run_steps",
]
