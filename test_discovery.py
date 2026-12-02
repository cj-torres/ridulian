"""Regression checks for the Mesa-derived scope and fixed scan budgets."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import index_folder as index


class ScopeTest(unittest.TestCase):
    def test_command_prefers_independent_engine_and_honors_older_explicit_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            canonical = root / "semantic-engine"
            legacy = root / "loa-semantic"
            for path in (canonical, legacy):
                path.touch(mode=0o755)
            with patch.object(index, "__file__", str(root / "src/ridulian/index_folder.py")), \
                    patch.dict(os.environ, {"PATH": tmp, "XDG_DATA_HOME": tmp}, clear=True):
                self.assertEqual(index.semantic_command(), str(canonical))
                os.environ["RIDULIAN_LOA_SEMANTIC"] = str(legacy)
                self.assertEqual(index.semantic_command(), str(legacy))
                os.environ["RIDULIAN_SEMANTIC_ENGINE"] = str(canonical)
                self.assertEqual(index.semantic_command(), str(canonical))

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
            self.assertIn("Update Semantic Engine", report.errors[0])
            self.assertEqual(call.call_count, 1)


if __name__ == "__main__":
    unittest.main()
