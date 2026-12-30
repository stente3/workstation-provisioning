import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from workstation_provisioning.models import PreflightError
from workstation_provisioning.preflight import (
    ensure_preflight,
    is_archcraft,
    parse_os_release,
    run_preflight,
)

ARCHCRAFT_OS_RELEASE = 'NAME="Archcraft"\nID=archcraft\nID_LIKE=arch\n'


class PreflightTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.packages = self.root / "packages"
        self.config = self.root / "config"
        self.packages.mkdir()
        (self.packages / "pacman.txt").write_text("git\n", encoding="utf-8")
        (self.packages / "aur.txt").write_text("brave-bin\n", encoding="utf-8")
        (self.config / "nvim").mkdir(parents=True)
        (self.config / "nvim" / "init.lua").write_text("-- test\n", encoding="utf-8")
        for rel in ("xdg-desktop-portal/portals.conf", "flameshot/flameshot.ini"):
            path = self.config / rel
            path.parent.mkdir(parents=True)
            path.write_text("[General]\n", encoding="utf-8")
        self.os_release = self.root / "os-release"
        self.os_release.write_text(ARCHCRAFT_OS_RELEASE, encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_checks(
        self,
        euid: int = 1000,
        which=lambda name: f"/usr/bin/{name}",
    ):
        return run_preflight(
            self.packages,
            self.config,
            os_release_path=self.os_release,
            euid=lambda: euid,
            which=which,
        )

    def test_parse_os_release(self) -> None:
        values = parse_os_release(self.os_release)
        self.assertEqual(values["ID"], "archcraft")
        self.assertTrue(is_archcraft(values))

    def test_archcraft_system_passes(self) -> None:
        report = self.run_checks()
        self.assertTrue(report.ok, report.failures)

    def test_root_user_fails(self) -> None:
        report = self.run_checks(euid=0)
        self.assertIn("non-root", {check.name for check in report.failures})

    def test_non_archcraft_fails(self) -> None:
        self.os_release.write_text('NAME="Ubuntu"\nID=ubuntu\n', encoding="utf-8")
        report = self.run_checks()
        self.assertIn("archcraft", {check.name for check in report.failures})

    def test_missing_pacman_fails(self) -> None:
        report = self.run_checks(which=lambda name: None if name == "pacman" else f"/usr/bin/{name}")
        self.assertIn("pacman", {check.name for check in report.failures})

    def test_missing_payload_fails(self) -> None:
        (self.config / "flameshot" / "flameshot.ini").unlink()
        report = self.run_checks()
        self.assertIn("payloads", {check.name for check in report.failures})

    def test_ensure_preflight_raises_on_failure(self) -> None:
        report = self.run_checks(euid=0)
        with self.assertRaisesRegex(PreflightError, "Preflight failed"):
            ensure_preflight(report)


if __name__ == "__main__":
    unittest.main()
