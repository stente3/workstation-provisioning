import logging
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from workstation_provisioning.backup import BackupManager
from workstation_provisioning.deploy import Deployer, DeployTarget, deploy_targets
from workstation_provisioning.models import ProvisionError

STAMP = "20260101-120000"
LOGGER = logging.getLogger("test")


class DeployTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.home = self.root / "home"
        self.config = self.root / "config"
        self.config.mkdir(parents=True)
        self.backup = BackupManager(STAMP, logger=LOGGER)
        self.deployer = Deployer(self.backup, logger=LOGGER)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_deploy_file_writes_and_is_idempotent(self) -> None:
        source = self.config / "a.ini"
        source.write_text("value=1\n", encoding="utf-8")
        target = self.home / ".config" / "a.ini"

        self.deployer.deploy_file(source, target)
        self.assertEqual(target.read_text(encoding="utf-8"), "value=1\n")
        self.assertFalse((target.parent / f"a.ini.bak-{STAMP}").exists())

        self.deployer.deploy_file(source, target)
        self.assertFalse((target.parent / f"a.ini.bak-{STAMP}").exists())

    def test_deploy_file_backs_up_changed_content(self) -> None:
        source = self.config / "a.ini"
        source.write_text("value=2\n", encoding="utf-8")
        target = self.home / "a.ini"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("value=1\n", encoding="utf-8")

        self.deployer.deploy_file(source, target)
        backup = target.parent / f"a.ini.bak-{STAMP}"
        self.assertEqual(backup.read_text(encoding="utf-8"), "value=1\n")
        self.assertEqual(target.read_text(encoding="utf-8"), "value=2\n")

    def test_deploy_symlink_creates_and_is_idempotent(self) -> None:
        source = self.config / "nvim"
        source.mkdir()
        target = self.home / ".config" / "nvim"

        self.deployer.deploy_symlink(source, target)
        self.assertTrue(target.is_symlink())
        self.assertEqual(target.resolve(), source.resolve())

        self.deployer.deploy_symlink(source, target)
        self.assertTrue(target.is_symlink())
        self.assertFalse((target.parent / f"nvim.bak-{STAMP}").exists())

    def test_deploy_symlink_moves_existing_directory_aside(self) -> None:
        source = self.config / "nvim"
        source.mkdir()
        target = self.home / ".config" / "nvim"
        target.mkdir(parents=True)
        (target / "old.lua").write_text("old", encoding="utf-8")

        self.deployer.deploy_symlink(source, target)
        self.assertTrue(target.is_symlink())
        backup = target.parent / f"nvim.bak-{STAMP}"
        self.assertTrue((backup / "old.lua").is_file())

    def test_missing_payload_raises(self) -> None:
        target = DeployTarget(
            source=self.config / "missing.ini",
            target=self.home / "missing.ini",
            kind="file",
        )
        with self.assertRaisesRegex(ProvisionError, "Missing config payload"):
            self.deployer.deploy((target,))

    def test_dry_run_does_not_mutate(self) -> None:
        deployer = Deployer(self.backup, dry_run=True, logger=LOGGER)
        source = self.config / "a.ini"
        source.write_text("value=1\n", encoding="utf-8")
        target = self.home / "a.ini"
        deployer.deploy_file(source, target)
        self.assertFalse(target.exists())

    def test_deploy_targets_layout(self) -> None:
        targets = deploy_targets(self.home, self.config)
        kinds = {target.target: target.kind for target in targets}
        self.assertEqual(kinds[self.home / ".config" / "nvim"], "symlink")
        self.assertEqual(
            kinds[self.home / ".config" / "xdg-desktop-portal" / "portals.conf"], "file"
        )
        self.assertEqual(kinds[self.home / ".config" / "flameshot" / "flameshot.ini"], "file")


if __name__ == "__main__":
    unittest.main()
