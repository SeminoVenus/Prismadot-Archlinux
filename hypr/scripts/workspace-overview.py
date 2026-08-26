#!/usr/bin/env python3
"""
Hyprland Interactive Workspace Overview Manager
Features:
- Live 2D grid overview of all Hyprland workspaces and open client windows
- Drag-and-drop windows between workspaces
- Click window to focus, click workspace to switch
- Triggered via SUPER + Tab
"""

import os
import sys
import json
import subprocess
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GtkLayerShell', '0.1')

from gi.repository import Gtk, Gdk, GtkLayerShell, GLib

TARGET_TYPE_TEXT = 0
TARGET_ENTRY = Gtk.TargetEntry.new("text/plain", Gtk.TargetFlags.SAME_APP, TARGET_TYPE_TEXT)

def hyprctl_json(cmd):
    try:
        res = subprocess.run(["hyprctl", cmd, "-j"], capture_output=True, text=True)
        return json.loads(res.stdout)
    except Exception as e:
        print(f"hyprctl error: {e}")
        return []

def move_window_to_workspace(win_address, ws_id):
    subprocess.run(["hyprctl", "dispatch", "movetoworkspacesilent", f"{ws_id},address:{win_address}"])

def focus_window(win_address):
    subprocess.run(["hyprctl", "dispatch", "focuswindow", f"address:{win_address}"])

def focus_workspace(ws_id):
    subprocess.run(["hyprctl", "dispatch", "workspace", str(ws_id)])

class WindowCard(Gtk.EventBox):
    def __init__(self, win_info, parent_overview):
        super().__init__()
        self.win_address = win_info.get("address", "")
        self.win_title = win_info.get("title", "Window")
        self.win_class = win_info.get("class", "App")
        self.parent_overview = parent_overview

        self.set_visible_window(True)

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.set_margin_start(8)
        box.set_margin_end(8)
        box.set_margin_top(6)
        box.set_margin_bottom(6)

        # App class icon/badge
        lbl_icon = Gtk.Label()
        lbl_icon.set_markup(f"<span font='Font Awesome 7 Free' foreground='#cba6f7'>󰘔</span>")
        box.pack_start(lbl_icon, False, False, 0)

        # Window Title Label
        display_text = self.win_title[:24] + "…" if len(self.win_title) > 24 else self.win_title
        lbl_title = Gtk.Label(label=display_text)
        lbl_title.set_ellipsize(3) # PANGO_ELLIPSIZE_END
        lbl_title.set_xalign(0.0)
        box.pack_start(lbl_title, True, True, 0)

        self.add(box)

        # CSS Styling for window card
        css_provider = Gtk.CssProvider()
        css = """
        eventbox {
            background-color: rgba(30, 30, 46, 0.85);
            border: 1px solid rgba(203, 166, 247, 0.4);
            border-radius: 10px;
            color: #cdd6f4;
            transition: all 0.2s ease;
        }
        eventbox:hover {
            background-color: rgba(168, 85, 247, 0.4);
            border-color: #cba6f7;
        }
        """
        css_provider.load_from_data(css.encode('utf-8'))
        self.get_style_context().add_provider(css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        # Enable Drag Source
        self.drag_source_set(Gdk.ModifierType.BUTTON1_MASK, [TARGET_ENTRY], Gdk.DragAction.MOVE)
        self.connect("drag-data-get", self.on_drag_data_get)
        self.connect("button-press-event", self.on_button_press)

    def on_drag_data_get(self, widget, drag_context, data, info, time):
        data.set_text(self.win_address, -1)

    def on_button_press(self, widget, event):
        if event.button == 1 and not (event.state & Gdk.ModifierType.BUTTON1_MASK):
            focus_window(self.win_address)
            self.parent_overview.close_overview()

class WorkspaceCard(Gtk.Frame):
    def __init__(self, ws_id, ws_name, clients, parent_overview, is_active=False):
        super().__init__()
        self.ws_id = ws_id
        self.parent_overview = parent_overview

        # Main Workspace Container Box
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.box.set_margin_start(10)
        self.box.set_margin_end(10)
        self.box.set_margin_top(10)
        self.box.set_margin_bottom(10)

        # Workspace Header Label
        header_text = f"Workspace {ws_id}" if ws_name == str(ws_id) else f"Workspace {ws_id} ({ws_name})"
        lbl_header = Gtk.Label()
        active_badge = " <span foreground='#a6e3a1'>● Active</span>" if is_active else ""
        lbl_header.set_markup(f"<span font='JetBrainsMono Nerd Font Bold 12' foreground='#cba6f7'>{header_text}</span>{active_badge}")
        lbl_header.set_xalign(0.0)
        self.box.pack_start(lbl_header, False, False, 0)

        # Scrolled / Flow Container for Window Cards
        self.flow_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.flow_box.set_size_request(240, 160)

        for client in clients:
            card = WindowCard(client, parent_overview)
            self.flow_box.pack_start(card, False, False, 0)

        if not clients:
            lbl_empty = Gtk.Label()
            lbl_empty.set_markup("<span foreground='#6c7086' font='Italic 11'>Drop windows here</span>")
            lbl_empty.set_xalign(0.5)
            lbl_empty.set_yalign(0.5)
            self.flow_box.pack_start(lbl_empty, True, True, 0)

        self.box.pack_start(self.flow_box, True, True, 0)
        
        # Clickable header / container eventbox
        eb = Gtk.EventBox()
        eb.add(self.box)
        eb.connect("button-press-event", self.on_ws_click)
        self.add(eb)

        # Drag Destination (Drop target for moving windows into this workspace)
        eb.drag_dest_set(Gtk.DestDefaults.ALL, [TARGET_ENTRY], Gdk.DragAction.MOVE)
        eb.connect("drag-data-received", self.on_drag_data_received)

        # Workspace Styling
        css_provider = Gtk.CssProvider()
        active_border = "border: 2px solid #a855f7; box-shadow: 0 0 15px rgba(168, 85, 247, 0.5);" if is_active else "border: 1px solid rgba(255, 255, 255, 0.15);"
        css = f"""
        frame {{
            background-color: rgba(20, 20, 32, 0.75);
            border-radius: 16px;
            {active_border}
            transition: all 0.25s ease;
        }}
        frame:hover {{
            border-color: #cba6f7;
            background-color: rgba(30, 30, 48, 0.85);
        }}
        """
        css_provider.load_from_data(css.encode('utf-8'))
        self.get_style_context().add_provider(css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def on_ws_click(self, widget, event):
        if event.button == 1:
            focus_workspace(self.ws_id)
            self.parent_overview.close_overview()

    def on_drag_data_received(self, widget, drag_context, x, y, data, info, time):
        win_address = data.get_text()
        if win_address:
            move_window_to_workspace(win_address, self.ws_id)
            Gtk.drag_finish(drag_context, True, False, time)
            self.parent_overview.reload_grid()

class OverviewWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Hyprland Overview")

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, True)

        self.set_visual(self.get_screen().get_rgba_visual())
        self.set_app_paintable(True)
        self.connect("destroy", Gtk.main_quit)
        self.connect("key-press-event", self.on_key_press)
        self.connect("draw", self.on_draw)

        self.main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.main_box.set_margin_start(40)
        self.main_box.set_margin_end(40)
        self.main_box.set_margin_top(40)
        self.main_box.set_margin_bottom(40)

        # Top Header Bar
        hdr = Gtk.Label()
        hdr.set_markup("<span font='JetBrainsMono Nerd Font Bold 22' foreground='#cba6f7'>󰮯 WORKSPACE OVERVIEW</span>")
        hdr.set_xalign(0.5)
        hdr.set_yalign(0.5)
        self.main_box.pack_start(hdr, False, False, 10)

        subhdr = Gtk.Label()
        subhdr.set_markup("<span font='JetBrainsMono Nerd Font 13' foreground='#a6adc8'>Drag and drop windows between workspaces to reorder • Click to switch • Esc to close</span>")
        subhdr.set_xalign(0.5)
        subhdr.set_yalign(0.5)
        self.main_box.pack_start(subhdr, False, False, 0)

        # Workspace Grid Container
        self.grid = Gtk.Grid()
        self.grid.set_column_spacing(20)
        self.grid.set_row_spacing(20)
        self.grid.set_halign(Gtk.Align.CENTER)
        self.grid.set_valign(Gtk.Align.CENTER)
        
        self.main_box.pack_start(self.grid, True, True, 10)
        self.add(self.main_box)

        self.reload_grid()
        self.show_all()

    def reload_grid(self):
        # Clear existing grid children
        for child in self.grid.get_children():
            self.grid.remove(child)

        workspaces = hyprctl_json("workspaces")
        clients = hyprctl_json("clients")
        active_ws_data = hyprctl_json("activeworkspace")
        active_ws_id = active_ws_data.get("id", 1) if isinstance(active_ws_data, dict) else 1

        # Map clients by workspace ID
        ws_clients = {}
        for c in clients:
            ws_id = c.get("workspace", {}).get("id", 1)
            ws_clients.setdefault(ws_id, []).append(c)

        # Collect workspace list (1..6 or dynamic)
        known_ids = set([w.get("id") for w in workspaces if w.get("id", 0) > 0])
        for i in range(1, 7):
            known_ids.add(i)
        
        sorted_ids = sorted(list(known_ids))[:8] # Up to 8 workspaces grid

        cols = 4
        for idx, ws_id in enumerate(sorted_ids):
            ws_info = next((w for w in workspaces if w.get("id") == ws_id), {})
            ws_name = str(ws_info.get("name", ws_id))
            c_list = ws_clients.get(ws_id, [])

            card = WorkspaceCard(ws_id, ws_name, c_list, self, is_active=(ws_id == active_ws_id))
            row = idx // cols
            col = idx % cols
            self.grid.attach(card, col, row, 1, 1)

        self.grid.show_all()

    def on_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        cr.set_source_rgba(0.06, 0.06, 0.10, 0.85)
        cr.rectangle(0, 0, width, height)
        cr.fill()

    def on_key_press(self, widget, event):
        keyval = event.keyval
        key_name = Gdk.keyval_name(keyval)
        if key_name in ["Escape", "Tab", "q"]:
            self.close_overview()

    def close_overview(self):
        Gtk.main_quit()

if __name__ == "__main__":
    app = OverviewWindow()
    Gtk.main()
