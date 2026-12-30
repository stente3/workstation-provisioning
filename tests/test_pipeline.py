import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from workstation_provisioning.cli import build_parser
from workstation_provisioning.models import ProvisionError
from workstation_provisioning.pipeline import default_steps


class PipelineTests(unittest.TestCase):
    def test_install_default_steps(self) -> None:
        self.assertEqual(
            default_steps(None), ["preflight", "packages", "prepare", "deploy"]
        )

    def test_only_selects_single_step(self) -> None:
        self.assertEqual(default_steps("packages"), ["packages"])

    def test_unknown_only_step_raises(self) -> None:
        with self.assertRaisesRegex(ProvisionError, "Unknown step"):
            default_steps("nope")

    def test_parser_accepts_install_dry_run(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["install", "--dry-run", "--yes"])
        self.assertEqual(args.command, "install")
        self.assertTrue(args.dry_run)
        self.assertTrue(args.yes)

    def test_parser_requires_command(self) -> None:
        parser = build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args([])


if __name__ == "__main__":
    unittest.main()
