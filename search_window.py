#!/usr/bin/python3
"""Search indexed documents by meaning in one local folder opened from Nemo."""

import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import threading

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, Gtk, Pango

if __package__:
    from .index_folder import semantic_argv
else:
    from index_folder import semantic_argv


def file_in_folder(root, candidate):
    """A result must still name a local file inside the selected folder."""
    if not isinstance(candidate, str) or not Path(candidate).is_absolute():
        return None
    try:
        file = Path(candidate)
        if not file.is_relative_to(root):
            return None
        path = file.resolve(strict=True)
        if path == file and path.is_file() and os.access(path, os.R_OK):
            return path
    except (OSError, RuntimeError, ValueError):
        pass
    return None


def ranked_files(root, passages):
    if not isinstance(passages, list):
        raise ValueError("Semantic Engine returned an unrecognized list of matches.")
    seen = set()
    for passage in passages:
        if not isinstance(passage, dict) or not isinstance(passage.get("text"), str):
            raise ValueError("Semantic Engine returned an unrecognized passage.")
        path = file_in_folder(root, passage.get("path"))
        if path is not None and path not in seen:
            seen.add(path)
            yield str(path.relative_to(root)), " ".join(passage["text"].split()), str(path)


def index_summary(report):
    names = ("discovered", "indexed", "skipped", "failed")
    if not isinstance(report, dict) or any(type(report.get(k)) is not int for k in names):
        raise ValueError("The indexer returned an unrecognized report.")
    message = " · ".join(f"{report[name]} {name}" for name in names)
    if report.get("limited"):
        message += ". A limit was reached. Select a smaller folder for fuller coverage."
    details = [str(item) for key in ("reasons", "errors") for item in report.get(key, [])]
    return message, "\n".join(details)


class SearchPanel(Gtk.Box):
    def __init__(self, root):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=8)
        self.root = root
        self.process = None
        self.cancelled = False
        self.connect("destroy", self.closed)
        folder = Gtk.Label(label=str(root), xalign=0, selectable=True, ellipsize=Pango.EllipsizeMode.MIDDLE)
        folder.set_tooltip_text(str(root))
        self.pack_start(folder, False, False, 0)
        top = Gtk.Box(spacing=6)
        self.entry = Gtk.SearchEntry(placeholder_text="Describe the file you want to find")
        self.entry.connect("activate", self.search)
        self.search_button = Gtk.Button.new_with_label("Search")
        self.search_button.connect("clicked", self.search)
        top.pack_start(self.entry, True, True, 0)
        top.add(self.search_button)
        self.pack_start(top, False, False, 0)
        self.model = Gtk.ListStore(str, str, str)
        self.results = Gtk.TreeView(model=self.model)
        self.results.get_selection().connect("changed", self.selected)
        self.results.connect("row-activated", lambda *_: self.open_selected(False))
        for position, title in enumerate(("File", "Matching passage")):
            text = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END)
            column = Gtk.TreeViewColumn(title, text, text=position)
            column.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
            column.set_resizable(True)
            column.set_fixed_width(225 if position == 0 else 350)
            column.set_expand(position == 1)
            self.results.append_column(column)
        scroll = Gtk.ScrolledWindow(min_content_height=100)
        scroll.add(self.results)
        self.pack_start(scroll, True, True, 0)
        self.excerpt = Gtk.Label(xalign=0, selectable=True, wrap=True, lines=3, ellipsize=Pango.EllipsizeMode.END)
        self.pack_start(self.excerpt, False, False, 0)
        self.status = Gtk.Label(label="Search indexed documents in this folder and its subfolders.",
                                xalign=0, selectable=True, wrap=True)
        self.pack_start(self.status, False, False, 0)
        self.details = Gtk.Expander(label="Index details")
        self.details_text = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        detail_scroll = Gtk.ScrolledWindow(min_content_height=78, max_content_height=120)
        detail_scroll.add(self.details_text)
        self.details.add(detail_scroll)
        self.pack_start(self.details, False, False, 0)
        bar = Gtk.Box(spacing=6)
        self.index_button = Gtk.Button.new_with_label("Index this folder")
        self.index_button.set_tooltip_text("Index up to 64 supported files, 8 MiB per file and 64 MiB in total.")
        self.index_button.connect("clicked", self.index)
        self.cancel = Gtk.Button.new_with_label("Cancel")
        self.cancel.connect("clicked", self.stop)
        self.open_button = Gtk.Button.new_with_label("Open file")
        self.open_button.connect("clicked", lambda *_: self.open_selected(False))
        self.folder_button = Gtk.Button.new_with_label("Open containing folder")
        self.folder_button.connect("clicked", lambda *_: self.open_selected(True))
        bar.add(self.index_button)
        bar.add(self.cancel)
        bar.pack_end(self.open_button, False, False, 0)
        bar.pack_end(self.folder_button, False, False, 0)
        self.pack_end(bar, False, False, 0)
        self.show_all()
        self.details.set_no_show_all(True)
        self.cancel.set_no_show_all(True)
        self.details.hide()
        self.cancel.hide()
        self.selected()
        self.entry.grab_focus()

    def selected(self, *_):
        model, row = self.results.get_selection().get_selected()
        self.open_button.set_sensitive(row is not None)
        self.folder_button.set_sensitive(row is not None)
        self.excerpt.set_text(model[row][1] if row is not None else "")

    def open_selected(self, folder):
        model, row = self.results.get_selection().get_selected()
        if row is None:
            return
        path = file_in_folder(self.root, model[row][2])
        if path is None:
            self.status.set_text("This file moved or is no longer available in this folder.")
            return
        try:
            Gio.AppInfo.launch_default_for_uri((path.parent if folder else path).as_uri(), None)
        except GLib.Error as error:
            self.status.set_text(error.message)

    def search(self, *_):
        query = self.entry.get_text().strip()
        if not query:
            self.status.set_text("Enter a description to search.")
            self.entry.grab_focus()
            return
        try:
            command = semantic_argv()
        except (ValueError, OSError) as exc:
            self.status.set_text(str(exc))
            return
        self.model.clear()
        self.start([*command, "directory-search", "--folder", str(self.root), "--limit", "30", "--", query], "search")

    def index(self, *_):
        script = Path(__file__).resolve().with_name("index_folder.py")
        self.start(["/usr/bin/python3", "-B", str(script), "--", str(self.root)], "index")

    def start(self, command, operation):
        if self.process is not None:
            return
        try:
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       text=True, encoding="utf-8", errors="replace", start_new_session=True)
        except OSError as error:
            self.status.set_text(f"Could not start {operation}: {error}")
            return
        self.process = process
        self.cancelled = False
        self.cancel.set_sensitive(True)
        self.cancel.show()
        self.details.hide()
        self.details.set_expanded(False)
        self.search_button.set_sensitive(False)
        self.index_button.set_sensitive(False)
        self.entry.set_sensitive(False)
        self.status.set_text("Searching indexed passages…" if operation == "search" else "Indexing this folder…")

        def wait():
            output, error = process.communicate()
            GLib.idle_add(self.finished, process, operation, output, error)

        threading.Thread(target=wait, daemon=True).start()

    def finished(self, process, operation, output, error):
        if process is not self.process:
            return
        self.process = None
        self.cancel.hide()
        self.search_button.set_sensitive(True)
        self.index_button.set_sensitive(True)
        self.entry.set_sensitive(True)
        if self.cancelled:
            self.status.set_text("Cancelled. Files already indexed remain searchable." if operation == "index" else "Search cancelled.")
            return
        try:
            if process.returncode and (operation != "index" or process.returncode != 1 or not output.strip()):
                raise ValueError(error.strip() or f"{operation.capitalize()} exited with status {process.returncode}.")
            payload = json.loads(output)
            if operation == "index":
                status, details = index_summary(payload)
                self.status.set_text(status)
                self.details_text.get_buffer().set_text(details)
                self.details.set_visible(bool(details))
            else:
                files = list(ranked_files(self.root, payload))
                for item in files:
                    self.model.append(item)
                if files:
                    self.results.get_selection().select_path(0)
                    self.status.set_text(f"{len(files)} matching file{'s' if len(files) != 1 else ''} in this folder.")
                else:
                    self.status.set_text("No indexed matches here. Use Index this folder to include supported documents.")
        except (TypeError, ValueError) as exc:
            self.status.set_text(str(exc))
        self.entry.grab_focus()

    def stop(self, *_):
        self.cancelled = True
        self.cancel.set_sensitive(False)
        if self.process is not None and self.process.poll() is None:
            try:
                os.killpg(self.process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

    def closed(self, *_):
        self.stop()
        self.process = None


def main():
    parser = argparse.ArgumentParser(description=__doc__, prog="ridulian")
    parser.add_argument("folder", type=Path, nargs="?", default=Path.home())
    args = parser.parse_args()
    try:
        root = args.folder.expanduser().resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Select a folder in Files.")
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"ridulian: {error}\n")
    window = Gtk.Window(title="Search by meaning")
    window.set_default_size(740, 480)
    window.set_icon_name("system-search")
    panel = SearchPanel(root)
    window.add(panel)
    header = Gtk.HeaderBar(title="Search by meaning", show_close_button=True)
    chooser = Gtk.FileChooserButton(title="Choose a directory to search",
                                   action=Gtk.FileChooserAction.SELECT_FOLDER)
    chooser.set_current_folder(str(root))
    chooser.set_filename(str(root))
    chooser.set_local_only(True)
    chooser.set_tooltip_text("Choose the directory whose index you want to use")
    def change_folder(button):
        candidate = button.get_filename()
        if candidate is None:
            return
        try:
            selected = Path(candidate).resolve(strict=True)
            if not selected.is_dir() or not os.access(selected, os.R_OK | os.X_OK):
                raise ValueError("Select a readable local directory.")
        except (OSError, RuntimeError, ValueError) as error:
            window.get_child().status.set_text(str(error))
            return
        window.get_child().destroy()
        window.add(SearchPanel(selected))
    chooser.connect("file-set", change_folder)
    header.pack_start(chooser)
    window.set_titlebar(header)
    header.show_all()
    window.connect("destroy", Gtk.main_quit)
    window.show()
    panel.entry.grab_focus()
    Gtk.main()


if __name__ == "__main__":
    main()
