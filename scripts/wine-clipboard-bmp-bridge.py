#!/usr/bin/env python3
"""
Lightweight X11 clipboard bridge for Wine applications (e.g. LINE).
When a screenshot tool puts only `image/png` into the clipboard, this daemon:
1. Saves the image to /tmp/wine_clipboard_screenshot.png
2. Takes X11 CLIPBOARD ownership via Gtk.Invisible and exposes `text/uri-list`
   (which Wine translates to Windows CF_HDROP so LINE can paste screenshots),
   alongside `image/png` and `image/bmp` for native Linux and other Wine apps.
"""

import signal
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

TEMP_PNG_PATH = "/tmp/wine_clipboard_screenshot.png"
TEMP_PNG_URI = f"file://{TEMP_PNG_PATH}\r\n".encode("utf-8")


class ClipboardWineBridge:
    def __init__(self):
        self.clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        self._updating = False
        self._png_bytes = b""
        self._bmp_bytes = b""

        self.owner = Gtk.Invisible()
        Gtk.selection_add_target(
            self.owner, Gdk.SELECTION_CLIPBOARD, Gdk.Atom.intern("text/uri-list", False), 3
        )
        Gtk.selection_add_target(
            self.owner, Gdk.SELECTION_CLIPBOARD, Gdk.Atom.intern("image/png", False), 1
        )
        Gtk.selection_add_target(
            self.owner, Gdk.SELECTION_CLIPBOARD, Gdk.Atom.intern("image/bmp", False), 2
        )
        self.owner.connect("selection-get", self._on_selection_get)

        self.clipboard.connect("owner-change", self.on_owner_change)
        GLib.timeout_add(300, self._check_once)

    def _check_once(self):
        self._maybe_bridge()
        return False

    def on_owner_change(self, clipboard, event):
        if self._updating:
            return
        GLib.timeout_add(80, self._check_once)

    def _on_selection_get(self, widget, selection_data, info, time):
        if info == 1 and self._png_bytes:
            selection_data.set(Gdk.Atom.intern("image/png", False), 8, self._png_bytes)
        elif info == 2 and self._bmp_bytes:
            selection_data.set(Gdk.Atom.intern("image/bmp", False), 8, self._bmp_bytes)
        elif info == 3:
            selection_data.set(Gdk.Atom.intern("text/uri-list", False), 8, TEMP_PNG_URI)

    def _maybe_bridge(self):
        if self._updating:
            return
        try:
            ok, targets = self.clipboard.wait_for_targets()
            if not ok or not targets:
                return
            names = {t.name() for t in targets}
            if "image/png" in names and "text/uri-list" not in names:
                pixbuf = self.clipboard.wait_for_image()
                if pixbuf is not None:
                    ok_png, png_bytes = pixbuf.save_to_bufferv("png", [], [])
                    ok_bmp, bmp_bytes = pixbuf.save_to_bufferv("bmp", [], [])
                    if not ok_png:
                        return
                    with open(TEMP_PNG_PATH, "wb") as f:
                        f.write(png_bytes)
                    self._png_bytes = png_bytes
                    self._bmp_bytes = bmp_bytes if ok_bmp else b""
                    self._updating = True
                    try:
                        Gtk.selection_owner_set(
                            self.owner, Gdk.SELECTION_CLIPBOARD, Gdk.CURRENT_TIME
                        )
                    finally:
                        GLib.timeout_add(250, self._clear_flag)
        except Exception as e:
            print("ClipboardWineBridge error:", e, flush=True)
            self._updating = False

    def _clear_flag(self):
        self._updating = False
        return False


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    ClipboardWineBridge()
    Gtk.main()


if __name__ == "__main__":
    main()
