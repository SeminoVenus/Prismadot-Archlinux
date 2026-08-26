#!/usr/bin/env python3
"""
Sexy Glassmorphic Power Menu
"""

import sys
import os
import subprocess
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GtkLayerShell', '0.1')

from gi.repository import Gtk, Gdk, GtkLayerShell

def run_action(cmd):
    try:
        subprocess.Popen(cmd, shell=True)
    except Exception as e:
        print(f"Error executing {cmd}: {e}")

class PowerMenuWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Power Menu")

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, True)
        # Blur the background if compositor supports it
        GtkLayerShell.set_namespace(self, "powermenu")

        self.set_visual(self.get_screen().get_rgba_visual())
        self.set_app_paintable(True)
        self.connect("destroy", Gtk.main_quit)
        self.connect("key-press-event", self.on_key_press)
        self.connect("draw", self.on_draw)

        # Center Container
        outer_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        outer_box.set_halign(Gtk.Align.CENTER)
        outer_box.set_valign(Gtk.Align.CENTER)

        # Greeting Title
        lbl_greeting = Gtk.Label()
        lbl_greeting.set_markup("<span font='JetBrainsMono Nerd Font Bold 48' foreground='#cdd6f4'>Goodbye</span>")
        lbl_greeting.set_margin_bottom(10)
        outer_box.pack_start(lbl_greeting, False, False, 0)
        
        lbl_sub = Gtk.Label()
        lbl_sub.set_markup("<span font='JetBrainsMono Nerd Font 14' foreground='#a6adc8'>What would you like to do?</span>")
        lbl_sub.set_margin_bottom(60)
        outer_box.pack_start(lbl_sub, False, False, 0)

        # Action Buttons Container
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=40)
        btn_box.set_halign(Gtk.Align.CENTER)

        # Custom CSS for sexy buttons
        css_provider = Gtk.CssProvider()
        css = """
        button.pwr-btn {
            background-color: rgba(30, 30, 46, 0.4);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 40px;
            min-width: 160px;
            min-height: 180px;
            padding: 0;
            transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
        }
        button.pwr-btn:hover, button.pwr-btn:focus {
            border: 1px solid rgba(255, 255, 255, 0.3);
            box-shadow: 0 15px 40px rgba(0, 0, 0, 0.5);
            background-color: rgba(255, 255, 255, 0.05);
        }
        button.pwr-btn:focus { outline: none; }
        
        button.pwr-btn label {
            transition: all 0.3s ease;
        }

        /* Poweroff */
        button.pwr-btn.poweroff label { color: #f38ba8; }
        button.pwr-btn.poweroff:hover, button.pwr-btn.poweroff:focus { background-color: rgba(243, 139, 168, 0.85); border-color: #f38ba8; }
        button.pwr-btn.poweroff:hover label, button.pwr-btn.poweroff:focus label { color: #11111b; }
        
        /* Reboot */
        button.pwr-btn.reboot label { color: #89b4fa; }
        button.pwr-btn.reboot:hover, button.pwr-btn.reboot:focus { background-color: rgba(137, 180, 250, 0.85); border-color: #89b4fa; }
        button.pwr-btn.reboot:hover label, button.pwr-btn.reboot:focus label { color: #11111b; }
        
        /* Sleep */
        button.pwr-btn.sleep label { color: #a6e3a1; }
        button.pwr-btn.sleep:hover, button.pwr-btn.sleep:focus { background-color: rgba(166, 227, 161, 0.85); border-color: #a6e3a1; }
        button.pwr-btn.sleep:hover label, button.pwr-btn.sleep:focus label { color: #11111b; }
        
        /* Logout */
        button.pwr-btn.logout label { color: #cba6f7; }
        button.pwr-btn.logout:hover, button.pwr-btn.logout:focus { background-color: rgba(203, 166, 247, 0.85); border-color: #cba6f7; }
        button.pwr-btn.logout:hover label, button.pwr-btn.logout:focus label { color: #11111b; }
        """
        css_provider.load_from_data(css.encode('utf-8'))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        # 1. Power Off
        btn_poweroff = self.create_button("󰐥", "Shut Down", "poweroff", "systemctl poweroff")
        btn_box.pack_start(btn_poweroff, False, False, 0)
        
        # 2. Reboot
        btn_reboot = self.create_button("󰑓", "Restart", "reboot", "systemctl reboot")
        btn_box.pack_start(btn_reboot, False, False, 0)

        # 3. Sleep
        btn_sleep = self.create_button("󰤄", "Sleep", "sleep", "systemctl suspend")
        btn_box.pack_start(btn_sleep, False, False, 0)

        # 4. Logout
        btn_logout = self.create_button("󰍃", "Log Out", "logout", "hyprctl dispatch exit || pkill Hyprland")
        btn_box.pack_start(btn_logout, False, False, 0)

        outer_box.pack_start(btn_box, False, False, 10)

        self.add(outer_box)
        self.show_all()
        
        # Set focus to power off by default
        btn_poweroff.grab_focus()

    def create_button(self, icon, label_text, css_class, cmd):
        btn = Gtk.Button()
        btn.get_style_context().add_class("pwr-btn")
        btn.get_style_context().add_class(css_class)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        box.set_valign(Gtk.Align.CENTER)
        
        # Icon
        lbl_icon = Gtk.Label()
        lbl_icon.set_markup(f"<span font='JetBrainsMono Nerd Font 48'>{icon}</span>")
        box.pack_start(lbl_icon, True, True, 0)

        # Text
        lbl_text = Gtk.Label()
        lbl_text.set_markup(f"<span font='JetBrainsMono Nerd Font Bold 14'>{label_text}</span>")
        box.pack_start(lbl_text, False, False, 0)

        btn.add(box)
        btn.connect("clicked", lambda b: self.trigger_action(cmd))
        return btn

    def trigger_action(self, cmd):
        Gtk.main_quit()
        run_action(cmd)

    def on_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        # Dim glass backdrop
        cr.set_source_rgba(0.04, 0.04, 0.06, 0.65)
        cr.rectangle(0, 0, width, height)
        cr.fill()

    def on_key_press(self, widget, event):
        keyname = Gdk.keyval_name(event.keyval)
        if keyname in ["Escape", "q"]:
            Gtk.main_quit()
        elif keyname == "Return":
            # Let the focused button handle it
            pass

if __name__ == "__main__":
    app = PowerMenuWindow()
    Gtk.main()
