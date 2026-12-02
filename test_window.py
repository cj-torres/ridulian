"""Exercise folder selection, ranked file actions and asynchronous GTK updates."""

import json
import os
from pathlib import Path
import signal
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from search_window import Gio, GLib, Gtk, SearchPanel, index_summary, main, ranked_files
from ridulian_nemo import Nemo, RidulianLocation


class FolderResults(unittest.TestCase):
    def test_ranking_is_scoped_deduplicated_and_keeps_the_best_passage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            selected = root / "Read here"
            selected.mkdir()
            first = selected / "report.md"
            second = selected / "budget.txt"
            neighbor = root / "private.txt"
            for path in (first, second, neighbor):
                path.touch()
            link = selected / "link.txt"
            link.symlink_to(neighbor)
            passages = [{"path": str(p), "text": str(i)}
                        for i, p in enumerate((neighbor, first, selected / "missing", link, second, first))]
            self.assertEqual(list(ranked_files(selected, passages)), [
                ("report.md", "1", str(first)), ("budget.txt", "4", str(second)),
            ])

    def test_partial_index_report_includes_counts_and_reasons(self):
        line, details = index_summary(dict(discovered=4, indexed=2, skipped=1, failed=1,
                                           limited=True, reasons=["Entry limit"], errors=["Unreadable report"]))
        self.assertIn("1 failed", line)
        self.assertIn("limit", line)
        self.assertEqual(details, "Entry limit\nUnreadable report")


@unittest.skipUnless(Gtk.init_check()[0], "requires a GTK display")
class SearchDialog(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.window = SearchPanel(self.root)
        self.addCleanup(self.window.destroy)

    def settle(self):
        end = time.monotonic() + 5
        context = GLib.MainContext.default()
        while self.window.process is not None and time.monotonic() < end:
            context.iteration(False)
            time.sleep(0.01)
        self.assertIsNone(self.window.process, self.window.status.get_text())

    def test_search_preserves_query_then_opens_only_the_selected_result(self):
        file = self.root / "team's notes.md"
        file.touch()
        fixture = self.root / "semantic"
        fixture.write_text("#!/usr/bin/python3\nimport json, sys\n"
                           f"assert sys.argv[1:] == {['directory-search', '--folder', str(self.root), '--limit', '30', '--', '--funding for tea?']!r}\n"
                           f"print({json.dumps([{'path': str(file), 'text': 'Tea budget for next year.'}])!r})\n")
        fixture.chmod(0o755)
        with patch.dict(os.environ, {"RIDULIAN_SEMANTIC_ENGINE": str(fixture), "RIDULIAN_SEMANTIC_CONFIG": ""}):
            self.window.entry.set_text("--funding for tea?")
            self.window.entry.emit("activate")
            self.settle()
        self.assertEqual(len(self.window.model), 1)
        self.assertIn("1 matching file", self.window.status.get_text())
        with patch.object(Gio.AppInfo, "launch_default_for_uri") as launch:
            self.window.open_button.clicked()
            launch.assert_called_with(file.as_uri(), None)
            self.window.folder_button.clicked()
            launch.assert_called_with(self.root.as_uri(), None)
            file.unlink()
            self.window.open_button.clicked()
            self.assertEqual(launch.call_count, 2)

    def test_standalone_opens_home_and_switches_directory(self):
        target = self.root / "selected folder"
        target.mkdir()

        def inspect():
            window = next(w for w in Gtk.Window.list_toplevels()
                          if w.get_title() == "Search by meaning" and isinstance(w.get_child(), SearchPanel))
            try:
                self.assertEqual(window.get_child().root, self.root)
                chooser = next(w for w in window.get_titlebar().get_children() if isinstance(w, Gtk.FileChooserButton))
                with patch.object(chooser, "get_filename", return_value=str(target)):
                    chooser.emit("file-set")
                self.assertEqual(window.get_child().root, target)
                self.assertIsNone(window.get_child().process)
            finally:
                window.destroy()

        with patch.dict(os.environ, {"HOME": str(self.root)}), patch.object(sys, "argv", ["ridulian"]), \
                patch.object(Gtk, "main", side_effect=inspect), patch.object(Gtk, "main_quit"):
            main()

    def test_partial_index_and_cancel(self):
        report = dict(discovered=2, indexed=1, skipped=0, failed=1, limited=False,
                      errors=["notes.pdf could not be read"], reasons=[])
        self.window.start([sys.executable, "-c", f"print({json.dumps(report)!r}); raise SystemExit(1)"], "index")
        self.settle()
        self.assertIn("1 failed", self.window.status.get_text())
        self.assertTrue(self.window.details.get_visible())
        self.window.start([sys.executable, "-c", "import time; time.sleep(60)"], "search")
        process = self.window.process
        self.window.cancel.clicked()
        self.settle()
        self.assertEqual(process.returncode, -signal.SIGTERM)
        self.assertTrue(self.window.entry.get_sensitive())
        self.assertIn("cancelled", self.window.status.get_text())

    def test_nemo_panel_is_local_lazy_and_releases_its_job_on_navigation(self):
        provider = RidulianLocation()
        self.assertIsInstance(provider, Nemo.LocationWidgetProvider)
        parent = Gtk.Window()
        self.addCleanup(parent.destroy)
        for uri in ("sftp://server.example/files", "trash:///", "file://server.example/share"):
            self.assertIsNone(provider.get_widget(uri, parent))
        folder = self.root / "Jo's 100% files"
        folder.mkdir()
        control = provider.get_widget(folder.as_uri(), parent)
        parent.add(control)
        parent.show()
        self.assertFalse(control.get_expanded())
        self.assertIsNone(control.get_child())
        # Nemo imports the installed Python package by name. Reproduce that
        # layout even when the source checkout has a different directory name.
        with tempfile.TemporaryDirectory() as packages:
            (Path(packages) / "ridulian").symlink_to(Path(__file__).resolve().parent, target_is_directory=True)
            with patch.object(sys, "path", [packages, *sys.path]):
                control.set_expanded(True)
        panel = control.get_child()
        self.assertEqual(panel.root, folder)
        self.assertIsNone(panel.process)
        self.assertFalse(panel.cancel.get_visible())
        panel.start([sys.executable, "-c", "import time; time.sleep(60)"], "search")
        process = panel.process
        parent.remove(control)
        self.assertIsNone(panel.process)
        process.wait(5)
        self.assertEqual(process.returncode, -signal.SIGTERM)


if __name__ == "__main__":
    unittest.main()
