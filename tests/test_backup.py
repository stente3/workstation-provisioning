import logging
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from workstation_provisioning.backup import BackupManager, validate_stamp
from workstation_provisioning.models import BackupError

STAMP = "20260101-120000"
LOGGER = logging.getLogger("test")


class BackupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_validate_stamp(self) -> None:
        self.assertEqual(validate_stamp(STAMP), STAMP)
        with self.assertRaises(BackupError):
            validate_stamp("2026-01-01")

    def test_absent_file_creates_directory_only(self) -> None:
        target = self.root / "nested" / "config.ini"
        manager = BackupManager(STAMP, logger=LOGGER)
        record = manager.prepare_file(target)
        self.assertEqual(record.status, "absent")
        self.assertTrue(target.parent.is_dir())
        self.assertFalse(target.exists())

    def test_existing_file_is_backed_up(self) -> None:
        target = self.root / "config.ini"
        target.write_text("old", encoding="utf-8")
        manager = BackupManager(STAMP, logger=LOGGER)
        record = manager.prepare_file(target)
        self.assertEqual(record.status, "backed-up")
        self.assertEqual(record.backup, self.root / f"config.ini.bak-{STAMP}")
        self.assertEqual(record.backup.read_text(encoding="utf-8"), "old")
        self.assertEqual(target.read_text(encoding="utf-8"), "old")

    def test_directory_at_file_path_raises(self) -> None:
        target = self.root / "config.ini"
        target.mkdir()
        manager = BackupManager(STAMP, logger=LOGGER)
        with self.assertRaisesRegex(BackupError, "found a directory"):
            manager.prepare_file(target)

    def test_backup_collision_raises(self) -> None:
        target = self.root / "config.ini"
        target.write_text("old", encoding="utf-8")
        (self.root / f"config.ini.bak-{STAMP}").write_text("existing", encoding="utf-8")
        manager = BackupManager(STAMP, logger=LOGGER)
        with self.assertRaisesRegex(BackupError, "already exists"):
            manager.prepare_file(target)

    def test_dry_run_does_not_mutate(self) -> None:
        target = self.root / "config.ini"
        target.write_text("old", encoding="utf-8")
        manager = BackupManager(STAMP, dry_run=True, logger=LOGGER)
        record = manager.prepare_file(target)
        self.assertEqual(record.status, "would-backup")
        self.assertFalse(record.backup.exists())

    def test_move_to_backup(self) -> None:
        target = self.root / "nvim"
        target.mkdir()
        (target / "init.lua").write_text("x", encoding="utf-8")
        manager = BackupManager(STAMP, logger=LOGGER)
        record = manager.move_to_backup(target)
        self.assertEqual(record.status, "moved")
        self.assertFalse(target.exists())
        self.assertTrue((record.backup / "init.lua").is_file())


if __name__ == "__main__":
    unittest.main()
