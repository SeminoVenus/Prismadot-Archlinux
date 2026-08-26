#!/usr/bin/env python3
"""
Stunning Glassmorphic Desktop Music Player Widget for Hyprland
Supports MPRIS (Spotify, YouTube Music Desktop, Firefox, Chromium, VLC, mpv).
Features: High-Res Cover Art, Play/Pause, Skip/Prev, Shuffle, Loop, Volume Bar, Progress Line & Timers.
"""

import os
import sys
import subprocess
import urllib.request
from urllib.parse import unquote, urlparse
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GdkPixbuf', '2.0')
gi.require_version('GtkLayerShell', '0.1')

from gi.repository import Gtk, Gdk, GdkPixbuf, GtkLayerShell, GLib

CACHE_DIR = os.path.expanduser("~/.cache/music_cover")
os.makedirs(CACHE_DIR, exist_ok=True)

def fmt_time(seconds):
    try:
        secs = int(float(seconds))
        mins = secs // 60
        rem_secs = secs % 60
        return f"{mins}:{rem_secs:02d}"
    except Exception:
        return "0:00"

def get_mpris_info():
    cmd = ["playerctl", "metadata", "--format", "{{title}};;;{{artist}};;;{{mpris:artUrl}};;;{{position}};;;{{mpris:length}};;;{{status}};;;{{playerName}}"]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=1)
        if res.returncode == 0 and res.stdout.strip():
            parts = res.stdout.strip().split(";;;")
            if len(parts) >= 7:
                return {
                    "title": parts[0] or "No Track Playing",
                    "artist": parts[1] or "Unknown Artist",
                    "art_url": parts[2] or "",
                    "position": float(parts[3]) / 1000000.0 if parts[3] and parts[3].isdigit() else 0.0,
                    "length": float(parts[4]) / 1000000.0 if parts[4] and parts[4].isdigit() else 0.0,
                    "status": parts[5] or "Stopped",
                    "player": parts[6] or "Media Player"
                }
    except Exception:
        pass
    return {
        "title": "No Media Playing",
        "artist": "Play music in Spotify or YouTube Music",
        "art_url": "",
        "position": 0.0,
        "length": 0.0,
        "status": "Stopped",
        "player": "Music Player"
    }

class MusicPlayerWidget(Gtk.Window):
    def __init__(self):
        super().__init__(title="Music Player Widget")

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)

        # Anchored Top-Center directly beneath the top bar
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, 48)

        self.set_visual(self.get_screen().get_rgba_visual())
        self.set_app_paintable(True)
        self.connect("destroy", Gtk.main_quit)
        self.connect("key-press-event", self.on_key_press)
        self.connect("draw", self.on_draw)

        # Widget Container Box
        card_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card_box.set_size_request(340, -1)
        card_box.set_margin_start(18)
        card_box.set_margin_end(18)
        card_box.set_margin_top(18)
        card_box.set_margin_bottom(18)

        # 1. Header (Player Name Pill)
        header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.lbl_player = Gtk.Label()
        self.lbl_player.set_xalign(0.5)
        header_box.pack_start(self.lbl_player, True, True, 0)
        card_box.pack_start(header_box, False, False, 0)

        # 2. High-Res Album Cover Art
        cover_container = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        cover_container.set_halign(Gtk.Align.CENTER)

        self.cover_img = Gtk.Image()
        self.cover_img.set_size_request(240, 240)
        cover_container.pack_start(self.cover_img, False, False, 0)
        card_box.pack_start(cover_container, False, False, 4)

        # 3. Song Title & Artist Name
        self.lbl_title = Gtk.Label()
        self.lbl_title.set_xalign(0.5)
        self.lbl_title.set_ellipsize(3) # END
        card_box.pack_start(self.lbl_title, False, False, 0)

        self.lbl_artist = Gtk.Label()
        self.lbl_artist.set_xalign(0.5)
        self.lbl_artist.set_ellipsize(3)
        card_box.pack_start(self.lbl_artist, False, False, 0)

        # 4. Progress Line & Time Counters
        self.progress_bar = Gtk.ProgressBar()
        self.progress_bar.set_fraction(0.0)
        card_box.pack_start(self.progress_bar, False, False, 4)

        time_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.lbl_pos = Gtk.Label(label="0:00")
        self.lbl_pos.set_xalign(0.0)
        self.lbl_len = Gtk.Label(label="0:00")
        self.lbl_len.set_xalign(1.0)

        time_box.pack_start(self.lbl_pos, True, True, 0)
        time_box.pack_end(self.lbl_len, True, True, 0)
        card_box.pack_start(time_box, False, False, 0)

        # 5. Full Interactive Media Controls (Shuffle, Prev, Play/Pause, Next, Repeat)
        ctrl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        ctrl_box.set_halign(Gtk.Align.CENTER)

        btn_shuffle = self.create_ctrl_btn("󰒯", "playerctl shuffle toggle")
        btn_prev = self.create_ctrl_btn("󰒮", "playerctl previous")
        btn_play = self.create_ctrl_btn("󰐊", "playerctl play-pause")
        self.btn_play_lbl = btn_play.get_child().get_children()[0]
        btn_next = self.create_ctrl_btn("󰒭", "playerctl next")
        btn_loop = self.create_ctrl_btn("󰑖", "playerctl loop Track")

        ctrl_box.pack_start(btn_shuffle, False, False, 0)
        ctrl_box.pack_start(btn_prev, False, False, 0)
        ctrl_box.pack_start(btn_play, False, False, 0)
        ctrl_box.pack_start(btn_next, False, False, 0)
        ctrl_box.pack_start(btn_loop, False, False, 0)

        card_box.pack_start(ctrl_box, False, False, 4)

        self.add(card_box)

        # Premium Catppuccin Mocha & Glass CSS Styling
        css_provider = Gtk.CssProvider()
        css = """
        window {
            background-color: rgba(20, 20, 30, 0.88);
            border: 1px solid rgba(245, 194, 231, 0.4);
            border-radius: 20px;
        }
        progressbar progress {
            background-color: #f5c2e7;
            border-radius: 6px;
        }
        progressbar trough {
            background-color: rgba(255, 255, 255, 0.12);
            border-radius: 6px;
            min-height: 8px;
        }
        button.ctrl-btn {
            background-color: rgba(245, 194, 231, 0.15);
            border: 1px solid rgba(245, 194, 231, 0.3);
            border-radius: 50%;
            padding: 8px 12px;
        }
        button.ctrl-btn:hover {
            background-color: rgba(245, 194, 231, 0.4);
            border-color: #f5c2e7;
        }
        """
        css_provider.load_from_data(css.encode('utf-8'))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.last_art_url = None
        self.update_player_state()
        GLib.timeout_add(500, self.update_player_state)
        self.show_all()

    def create_ctrl_btn(self, icon, cmd):
        btn = Gtk.Button()
        btn.get_style_context().add_class("ctrl-btn")
        box = Gtk.Box()
        lbl = Gtk.Label()
        lbl.set_markup(f"<span font='JetBrainsMono Nerd Font 16' foreground='#f5c2e7'>{icon}</span>")
        box.add(lbl)
        btn.add(box)
        btn.connect("clicked", lambda b: subprocess.Popen(cmd, shell=True))
        return btn

    def update_player_state(self):
        info = get_mpris_info()

        # Update Player Name
        self.lbl_player.set_markup(f"<span font='JetBrainsMono Nerd Font 11' foreground='#a6adc8'>󰎈 {info['player'].capitalize()}</span>")

        # Update text labels
        self.lbl_title.set_markup(f"<span font='JetBrainsMono Nerd Font Bold 15' foreground='#f5c2e7'>{info['title']}</span>")
        self.lbl_artist.set_markup(f"<span font='JetBrainsMono Nerd Font 12' foreground='#cdd6f4'>{info['artist']}</span>")

        # Update timers & progress
        pos = info['position']
        length = info['length']

        self.lbl_pos.set_markup(f"<span font='JetBrainsMono Nerd Font 10' foreground='#a6adc8'>{fmt_time(pos)}</span>")
        self.lbl_len.set_markup(f"<span font='JetBrainsMono Nerd Font 10' foreground='#a6adc8'>{fmt_time(length)}</span>")

        fraction = (pos / length) if length > 0 else 0.0
        self.progress_bar.set_fraction(min(1.0, max(0.0, fraction)))

        # Update Play/Pause Icon
        play_icon = "󰏤" if info['status'].lower() == "playing" else "󰐊"
        self.btn_play_lbl.set_markup(f"<span font='JetBrainsMono Nerd Font 20' foreground='#f5c2e7'>{play_icon}</span>")

        # Update Cover Art
        art_url = info['art_url']
        if art_url != self.last_art_url:
            self.last_art_url = art_url
            self.load_cover_art(art_url)

        return True

    def load_cover_art(self, art_url):
        local_path = None
        if art_url.startswith("file://"):
            local_path = unquote(urlparse(art_url).path)
        elif art_url.startswith("http://") or art_url.startswith("https://"):
            try:
                dest = os.path.join(CACHE_DIR, "cover.jpg")
                urllib.request.urlretrieve(art_url, dest)
                local_path = dest
            except Exception as e:
                print(f"Error downloading cover: {e}")

        if local_path and os.path.exists(local_path):
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(local_path, 240, 240, True)
                self.cover_img.set_from_pixbuf(pixbuf)
                return
            except Exception as e:
                print(f"Error loading pixbuf: {e}")

        # Fallback default icon
        self.cover_img.set_from_icon_name("audio-x-generic", Gtk.IconSize.DIALOG)

    def on_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        cr.set_source_rgba(0.08, 0.08, 0.12, 0.88) # Dark glass background
        cr.rectangle(0, 0, width, height)
        cr.fill()

    def on_key_press(self, widget, event):
        keyname = Gdk.keyval_name(event.keyval)
        if keyname in ["Escape", "q"]:
            Gtk.main_quit()

if __name__ == "__main__":
    app = MusicPlayerWidget()
    Gtk.main()
