import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from workstation_provisioning.manifests import load_manifest, parse_manifest
from workstation_provisioning.models import ManifestError


class ManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, name: str, content: str) -> Path:
        path = self.dir / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_parses_packages_and_ignores_comments_and_blanks(self) -> None:
        path = self.write(
            "pacman.txt",
            "# header\n\ngit\npython-pytest  # inline comment\nneovim\n",
        )
        self.assertEqual(parse_manifest(path), ("git", "python-pytest", "neovim"))

    def test_rejects_duplicate_package(self) -> None:
        path = self.write("pacman.txt", "git\ngit\n")
        with self.assertRaisesRegex(ManifestError, "duplicate"):
            parse_manifest(path)

    def test_rejects_invalid_package_name(self) -> None:
        path = self.write("pacman.txt", "bad name\n")
        with self.assertRaisesRegex(ManifestError, "invalid package name"):
            parse_manifest(path)

    def test_missing_manifest_raises(self) -> None:
        with self.assertRaisesRegex(ManifestError, "Manifest not found"):
            parse_manifest(self.dir / "missing.txt")

    def test_loads_both_manifests(self) -> None:
        self.write("pacman.txt", "git\n")
        self.write("aur.txt", "brave-bin\n")
        manifest = load_manifest(self.dir)
        self.assertEqual(manifest.pacman, ("git",))
        self.assertEqual(manifest.aur, ("brave-bin",))


if __name__ == "__main__":
    unittest.main()
