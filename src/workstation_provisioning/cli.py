"""Command line interface for workstation provisioning."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from workstation_provisioning import __version__
from workstation_provisioning.backup import generate_stamp
from workstation_provisioning.logging_setup import configure_logging
from workstation_provisioning.managers import CommandRunner
from workstation_provisioning.models import ProvisionError
from workstation_provisioning.paths import CONFIG_DIR, PACKAGES_DIR, default_home, log_dir
from workstation_provisioning.pipeline import (
    Environment,
    default_steps,
    doctor_report,
    run_steps,
)

MUTATING_COMMANDS = {"install", "packages", "prepare", "deploy"}


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="workstation-provisioning",
        description="Declarative provisioning for Archcraft workstations.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--dry-run", action="store_true", help="show actions without changing the system"
    )
    common.add_argument("--yes", action="store_true", help="skip confirmation prompts")
    common.add_argument("--verbose", action="store_true", help="enable debug logging")
    common.add_argument("--log-file", type=Path, help="also write logs to this file")

    subparsers = parser.add_subparsers(dest="command", required=True)

    install = subparsers.add_parser(
        "install", parents=[common], help="run preflight, packages, prepare and deploy"
    )
    install.add_argument("--only", help="run a single step (preflight, packages, prepare, deploy)")

    subparsers.add_parser("preflight", parents=[common], help="validate the host")
    subparsers.add_parser("packages", parents=[common], help="install packages from manifests")
    subparsers.add_parser("prepare", parents=[common], help="create configuration directories")
    subparsers.add_parser("deploy", parents=[common], help="prepare and deploy configurations")
    subparsers.add_parser("doctor", parents=[common], help="inspect current system state")
    return parser


def _confirm(prompt: str) -> bool:
    try:
        answer = input(f"{prompt} [y/N] ").strip().lower()
    except EOFError:
        return False
    return answer in {"y", "yes"}


def _make_env(args: argparse.Namespace, logger: logging.Logger) -> Environment:
    return Environment(
        home=default_home(),
        packages_dir=PACKAGES_DIR,
        config_dir=CONFIG_DIR,
        runner=CommandRunner(),
        logger=logger,
        stamp=generate_stamp(),
        dry_run=args.dry_run,
    )


def _steps_for(args: argparse.Namespace) -> list[str]:
    if args.command == "install":
        return default_steps(args.only)
    if args.command == "deploy":
        return ["prepare", "deploy"]
    return [args.command]


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point of the CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    log_path: Path | None = args.log_file
    if log_path is None and args.command == "install" and not args.dry_run:
        log_path = log_dir(default_home()) / "install.log"

    logger = configure_logging(verbose=args.verbose, log_file=log_path)
    env = _make_env(args, logger)

    try:
        if args.command == "doctor":
            checks = doctor_report(env)
            for name, ok, detail in checks:
                logger.info("[%s] %s: %s", "ok" if ok else "FAIL", name, detail)
            return 0

        if args.command in MUTATING_COMMANDS and not args.dry_run and not args.yes:
            if not _confirm(f"Continue with '{args.command}'?"):
                logger.info("aborted")
                return 1

        run_steps(env, _steps_for(args))
        return 0
    except ProvisionError as exc:
        logger.error("%s", exc)
        return 1
    except KeyboardInterrupt:
        logger.error("interrupted")
        return 130


if __name__ == "__main__":
    sys.exit(main())
