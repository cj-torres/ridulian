"""Nemo's folder-location extension for Ridulian."""

from pathlib import Path
from urllib.parse import urlsplit

import gi

gi.require_version("Nemo", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GObject, Gtk, Nemo


class RidulianLocation(GObject.GObject, Nemo.LocationWidgetProvider):
    def get_widget(self, uri, window):
        parts = urlsplit(uri)
        if parts.scheme != "file" or parts.netloc not in ("", "localhost"):
            return None
        filename = Gio.File.new_for_uri(uri).get_path()
        if not filename or not Path(filename).is_absolute():
            return None
        control = Gtk.Expander(label="Search by meaning…", margin_start=8, margin_end=8)
        control.connect("notify::expanded", self.expanded, Path(filename))
        control.connect("parent-set", self.reparented)
        control.show()
        return control

    def expanded(self, control, _, folder):
        if not control.get_expanded() or control.get_child() is not None:
            return
        from ridulian.search_window import SearchPanel

        try:
            root = folder.resolve(strict=True)
            if not root.is_dir():
                raise ValueError("This folder is no longer available.")
        except (OSError, RuntimeError, ValueError) as error:
            message = Gtk.Label(label=str(error), xalign=0, selectable=True)
            control.add(message)
            message.show()
            return
        panel = SearchPanel(root)
        control.add(panel)
        panel.entry.grab_focus()

    def reparented(self, control, old_parent):
        if old_parent is not None and control.get_parent() is None:
            child = control.get_child()
            if child is not None:
                child.destroy()
