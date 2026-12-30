import logging
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from workstation_provisioning.managers import (
    AurManager,
    CommandResult,
    CommandRunner,
    PacmanManager,
    detect_aur_helper,
    resolve_aur_helper,
)
from workstation_provisioning.models import PreflightError, ProvisionError

LOGGER = logging.getLogger("test")


class FakeRunner(CommandRunner):
    def __init__(self, returncode: int = 0, stdout: str = "") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.calls: list[list[str]] = []

    def run(self, argv) -> int:
        self.calls.append(list(argv))
        return self.returncode

    def capture(self, argv) -> CommandResult:
        self.calls.append(list(argv))
        return CommandResult(self.returncode, self.stdout, "")


class ManagerTests(unittest.TestCase):
    def test_pacman_command(self) -> None:
        manager = PacmanManager(FakeRunner(), logger=LOGGER)
        command = manager.build_command(["git", "neovim"])
        self.assertEqual(
            command,
            ["sudo", "pacman", "-S", "--needed", "--noconfirm", "git", "neovim"],
        )

    def test_pacman_install_runs_command(self) -> None:
        runner = FakeRunner()
        manager = PacmanManager(runner, logger=LOGGER)
        manager.install(["git"])
        self.assertEqual(runner.calls, [["sudo", "pacman", "-S", "--needed", "--noconfirm", "git"]])

    def test_failing_install_raises(self) -> None:
        manager = PacmanManager(FakeRunner(returncode=1), logger=LOGGER)
        with self.assertRaisesRegex(ProvisionError, "exit code 1"):
            manager.install(["git"])

    def test_dry_run_does_not_execute(self) -> None:
        runner = FakeRunner()
        manager = PacmanManager(runner, dry_run=True, logger=LOGGER)
        manager.install(["git"])
        self.assertEqual(runner.calls, [])

    def test_aur_command_uses_helper(self) -> None:
        manager = AurManager(FakeRunner(), "paru", logger=LOGGER)
        self.assertEqual(
            manager.build_command(["brave-bin"]),
            ["paru", "-S", "--needed", "--noconfirm", "brave-bin"],
        )

    def test_empty_package_list_is_noop(self) -> None:
        runner = FakeRunner()
        manager = PacmanManager(runner, logger=LOGGER)
        manager.install([])
        self.assertEqual(runner.calls, [])

    def test_detect_aur_helper_prefers_order(self) -> None:
        available = {"paru"}
        helper = detect_aur_helper(which=lambda name: name if name in available else None)
        self.assertEqual(helper, "paru")

    def test_resolve_aur_helper_fails_when_missing(self) -> None:
        with self.assertRaisesRegex(PreflightError, "No AUR helper"):
            resolve_aur_helper(which=lambda _name: None)

    def test_installed_packages_parses_capture(self) -> None:
        runner = FakeRunner(stdout="git\nneovim\n")
        manager = PacmanManager(runner, logger=LOGGER)
        self.assertEqual(manager.installed_packages(), {"git", "neovim"})


if __name__ == "__main__":
    unittest.main()
