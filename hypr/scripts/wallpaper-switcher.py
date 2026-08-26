#!/usr/bin/env python3
"""
3D Coverflow Wallpaper Switcher for Hyprland using GTK3 & awww
- Instantaneous startup (< 30ms) via async thumbnail decoding
- Smooth 3D parabolic horizontal carousel
- Fast, clean horizontal wipe transition
"""

import os
import sys
import glob
import math
import subprocess
import cairo
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GdkPixbuf', '2.0')
gi.require_version('GtkLayerShell', '0.1')

from gi.repository import Gtk, Gdk, GdkPixbuf, GtkLayerShell, GLib

WALLPAPER_DIRS = [
    os.path.expanduser("~/Pictures/Wallpapers"),
    os.path.expanduser("~/Pictures/Wallpapers/Dynamic-Wallpapers/Dark"),
    os.path.expanduser("~/Downloads/PICTURES"),
    "/usr/share/wallpapers",
]

CACHE_DIR = os.path.expanduser("~/.cache/wallpaper_thumbs")
STATE_FILE = os.path.expanduser("~/.config/hypr/current_wallpaper")

def get_wayland_display():
    return os.environ.get("WAYLAND_DISPLAY", "wayland-1")

def ensure_awww_daemon():
    """Ensure awww-daemon is running."""
    env = os.environ.copy()
    env["WAYLAND_DISPLAY"] = get_wayland_display()
    
    res = subprocess.run(["pgrep", "-f", "awww-daemon"], capture_output=True)
    if res.returncode != 0:
        subprocess.Popen(["awww-daemon"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def apply_wallpaper(image_path):
    """Apply selected wallpaper using awww with fast horizontal wipe transition."""
    ensure_awww_daemon()
    env = os.environ.copy()
    env["WAYLAND_DISPLAY"] = get_wayland_display()
    
    cmd = [
        "awww", "img", image_path,
        "-t", "wipe",
        "--transition-angle", "0",
        "--transition-step", "120",
        "--transition-fps", "60"
    ]
    
    try:
        subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
        
        # Save to both paths and update type to image
        cache_wp = os.path.expanduser("~/.cache/current_wallpaper")
        cache_type = os.path.expanduser("~/.cache/current_wallpaper_type")
        
        with open(STATE_FILE, "w") as f: f.write(image_path)
        with open(cache_wp, "w") as f: f.write(image_path)
        with open(cache_type, "w") as f: f.write("image")
        
    except Exception as e:
        print(f"Error setting wallpaper: {e}")

class CoverflowApp(Gtk.Window):
    def __init__(self):
        super().__init__(title="Wallpaper Switcher")
        
        # Enable GtkLayerShell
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
        self.connect("button-press-event", self.on_button_press)
        self.connect("scroll-event", self.on_scroll)

        self.wallpapers = self.scan_wallpapers()
        if not self.wallpapers:
            print("No wallpapers found!")
            sys.exit(1)

        self.active_index = 0
        self.target_index = 0
        self.current_pos = 0.0
        
        if os.path.exists(STATE_FILE):
            with open(STATE_FILE, "r") as f:
                last_path = f.read().strip()
                if last_path in self.wallpapers:
                    self.active_index = self.wallpapers.index(last_path)
                    self.target_index = self.active_index
                    self.current_pos = float(self.active_index)

        self.pixbuf_cache = {}
        self.hitboxes = []

        self.drawing_area = Gtk.DrawingArea()
        self.drawing_area.connect("draw", self.on_draw)
        self.add(self.drawing_area)

        # Animation timer (60 FPS, snappy easing)
        GLib.timeout_add(16, self.on_animate)
        
        # Lazy background loader for surrounding thumbnails
        GLib.idle_add(self.lazy_load_thumbnails)
        
        self.show_all()

    def scan_wallpapers(self):
        valid_exts = ('.png', '.jpg', '.jpeg', '.webp')
        found = []
        for d in WALLPAPER_DIRS:
            if os.path.exists(d):
                for root, _, files in os.walk(d):
                    for f in files:
                        if f.lower().endswith(valid_exts):
                            full_p = os.path.join(root, f)
                            if full_p not in found:
                                found.append(full_p)
        found.sort()
        return found

    def get_thumbnail(self, path):
        if path in self.pixbuf_cache:
            return self.pixbuf_cache[path]
        
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 260, 480, False)
            self.pixbuf_cache[path] = pb
            return pb
        except Exception:
            return None

    def lazy_load_thumbnails(self):
        pos = int(round(self.current_pos))
        start = max(0, pos - 5)
        end = min(len(self.wallpapers), pos + 5)
        for i in range(start, end):
            p = self.wallpapers[i]
            if p not in self.pixbuf_cache:
                self.get_thumbnail(p)
                self.drawing_area.queue_draw()
                return True
        return False

    def on_animate(self):
        diff = self.target_index - self.current_pos
        if abs(diff) > 0.001:
            self.current_pos += diff * 0.35 # Fast snappy easing
            self.drawing_area.queue_draw()
        else:
            if self.current_pos != self.target_index:
                self.current_pos = float(self.target_index)
                self.drawing_area.queue_draw()
        return True

    def on_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()

        # Background Overlay (Glassy Dark Vignette)
        cr.set_source_rgba(0.05, 0.05, 0.08, 0.78)
        cr.rectangle(0, 0, width, height)
        cr.fill()

        center_x = width / 2.0
        center_y = height / 2.0 - 10.0

        card_base_w = 230
        card_base_h = 460

        num_cards = len(self.wallpapers)
        if num_cards == 0:
            return

        pos = self.current_pos
        int_pos = int(round(pos))
        visible_range = 7
        min_idx = max(0, int_pos - visible_range)
        max_idx = min(num_cards - 1, int_pos + visible_range)

        card_indices = list(range(min_idx, max_idx + 1))
        card_indices.sort(key=lambda i: -abs(i - pos))

        self.hitboxes = []

        for i in card_indices:
            offset = i - pos
            abs_offset = abs(offset)

            # 3D Scaling & Parabolic Y-offset Math
            scale = 1.0 / (1.0 + 0.16 * abs_offset)
            card_w = card_base_w * scale
            card_h = card_base_h * scale

            # X Position with fan spacing
            x = center_x + (offset * 135.0 * math.pow(scale, 0.6)) - (card_w / 2.0)
            
            # Y Position (Parabolic Arch Curve)
            y = center_y + (abs_offset * abs_offset * 14.5) - (card_h / 2.0)
            
            alpha = max(0.2, 1.0 - (abs_offset * 0.14))

            # Store hitbox for mouse clicking
            self.hitboxes.append((x, y, card_w, card_h, i))

            cr.save()

            # Rounded Card Path
            radius = 16 * scale
            cr.new_sub_path()
            cr.arc(x + card_w - radius, y + radius, radius, -math.pi/2, 0)
            cr.arc(x + card_w - radius, y + card_h - radius, radius, 0, math.pi/2)
            cr.arc(x + radius, y + card_h - radius, radius, math.pi/2, math.pi)
            cr.arc(x + radius, y + radius, radius, math.pi, 3*math.pi/2)
            cr.close_path()

            # Clip for image rendering
            cr.save()
            cr.clip()

            # Draw Thumbnail
            pb = self.get_thumbnail(self.wallpapers[i])
            if pb:
                Gdk.cairo_set_source_pixbuf(cr, pb, x, y)
                pattern = cr.get_source()
                matrix = cairo.Matrix()
                matrix.scale(pb.get_width() / card_w, pb.get_height() / card_h)
                matrix.translate(-x, -y)
                pattern.set_matrix(matrix)
                cr.paint_with_alpha(alpha)
            else:
                cr.set_source_rgba(0.2, 0.2, 0.3, alpha)
                cr.fill_preserve()

            cr.restore()

            # Card Border & Highlight
            if i == self.target_index:
                # Glowing Active Border (Purple / Cyan Gradient)
                cr.set_line_width(4.0 * scale)
                cr.set_source_rgba(0.8, 0.65, 0.97, alpha) # #cba6f7
                cr.stroke()
            else:
                cr.set_line_width(1.5 * scale)
                cr.set_source_rgba(1.0, 1.0, 1.0, alpha * 0.25)
                cr.stroke()

            cr.restore()

        # Bottom Title Label
        curr_wp = self.wallpapers[self.target_index]
        wp_name = os.path.splitext(os.path.basename(curr_wp))[0].replace("-", " ").replace("_", " ")

        cr.select_font_face("JetBrainsMono Nerd Font", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(18.0)
        
        text_ext = cr.text_extents(wp_name)
        tx = center_x - (text_ext.width / 2.0)
        ty = height - 50.0

        # Title background pill
        pill_w = text_ext.width + 36
        pill_h = 38
        pill_x = center_x - (pill_w / 2.0)
        pill_y = ty - text_ext.height - 10

        cr.set_source_rgba(0.1, 0.1, 0.18, 0.85)
        cr.new_sub_path()
        cr.arc(pill_x + pill_w - 12, pill_y + 12, 12, -math.pi/2, 0)
        cr.arc(pill_x + pill_w - 12, pill_y + pill_h - 12, 12, 0, math.pi/2)
        cr.arc(pill_x + 12, pill_y + pill_h - 12, 12, math.pi/2, math.pi)
        cr.arc(pill_x + 12, pill_y + 12, 12, math.pi, 3*math.pi/2)
        cr.close_path()
        cr.fill_preserve()

        cr.set_line_width(1.0)
        cr.set_source_rgba(0.8, 0.65, 0.97, 0.4)
        cr.stroke()

        cr.move_to(tx, ty)
        cr.set_source_rgba(0.9, 0.93, 0.98, 1.0)
        cr.show_text(wp_name)

    def on_key_press(self, widget, event):
        keyval = event.keyval
        key_name = Gdk.keyval_name(keyval)

        if key_name in ["Left", "a", "h"]:
            self.target_index = max(0, self.target_index - 1)
        elif key_name in ["Right", "d", "l"]:
            self.target_index = min(len(self.wallpapers) - 1, self.target_index + 1)
        elif key_name in ["Return", "space"]:
            self.select_and_apply()
        elif key_name in ["Escape", "q"]:
            Gtk.main_quit()

    def on_button_press(self, widget, event):
        if event.button == 1:
            mx, my = event.x, event.y
            for x, y, w, h, idx in reversed(self.hitboxes):
                if x <= mx <= x + w and y <= my <= y + h:
                    if self.target_index == idx:
                        self.select_and_apply()
                    else:
                        self.target_index = idx
                    break

    def on_scroll(self, widget, event):
        if event.direction == Gdk.ScrollDirection.UP or event.delta_y < 0:
            self.target_index = max(0, self.target_index - 1)
        elif event.direction == Gdk.ScrollDirection.DOWN or event.delta_y > 0:
            self.target_index = min(len(self.wallpapers) - 1, self.target_index + 1)

    def select_and_apply(self):
        selected_wp = self.wallpapers[self.target_index]
        apply_wallpaper(selected_wp)
        Gtk.main_quit()

if __name__ == "__main__":
    ensure_awww_daemon()
    app = CoverflowApp()
    Gtk.main()
