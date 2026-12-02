"""Regression checks for the Mesa-derived scope and fixed scan budgets."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import index_folder as index


class ScopeTest(unittest.TestCase):
    def test_mesa_build_and_package_rules_skip_only_matching_folders(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            docs = [
                "project/Cargo.toml", "project/target/generated.md",
                "manuscript/target/intended.md", "vendor/modules.txt", "vendor/generated.md",
                "env/pyvenv.cfg", "env/generated.md", "node_modules/a.md", "notes/local.md",
                ".private/hidden.md", "scan/image.png",
            ]
            for name in docs:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture")
            (root / "linked").symlink_to(root / "notes", target_is_directory=True)
            (root / "duplicated.md").symlink_to(root / "notes/local.md")
            report = index.Scan()
            found = {str(f.relative_to(root)) for f in index.discover(root, report)}
            self.assertEqual(found, {"manuscript/target/intended.md", "notes/local.md"})
            self.assertFalse(report.limited)

    def test_limits_are_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for i in range(4):
                (root / f"{i}.md").write_text("data")
            for cap in ("MAX_ENTRIES", "MAX_FILES"):
                with self.subTest(cap=cap), patch.object(index, cap, 2):
                    report = index.Scan()
                    self.assertEqual(len(list(index.discover(root, report))), 2)
                    self.assertTrue(report.limited)

    def test_existing_registration_is_required_and_old_cli_does_no_writes(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(index, "semantic_argv", return_value=["fixture"]), \
                patch.object(index, "check_result", return_value="ingest path") as call:
            (Path(folder) / "a.md").write_text("data")
            report = index.index_folder(folder)
            self.assertEqual(report.indexed, 0)
            self.assertEqual(report.failed, 1)
            self.assertIn("Update LOA Semantic", report.errors[0])
            self.assertEqual(call.call_count, 1)


if __name__ == "__main__":
    unittest.main()
