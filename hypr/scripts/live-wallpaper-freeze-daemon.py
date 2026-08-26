#!/usr/bin/env python3
"""
Hyprland Live Wallpaper Auto-Freeze Daemon
Listens to Hyprland's socket2 events and automatically freezes (pauses)
mpvpaper whenever applications are maximized or in fullscreen on active workspaces,
and instantly resumes playback when windows are unmaximized or the desktop is visible.
"""

import os
import sys
import json
import time
import socket
import select
import subprocess
import signal
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)

SOCKET_PATH = "/tmp/mpvpaper.sock"

def get_hyprland_socket():
    sig = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
    xdg_runtime = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    if not sig:
        hypr_dir = os.path.join(xdg_runtime, "hypr")
        if os.path.exists(hypr_dir):
            instances = [d for d in os.listdir(hypr_dir) if os.path.isdir(os.path.join(hypr_dir, d))]
            if instances:
                sig = sorted(instances, key=lambda d: os.path.getmtime(os.path.join(hypr_dir, d)), reverse=True)[0]
    
    if sig:
        sock = os.path.join(xdg_runtime, "hypr", sig, ".socket2.sock")
        if os.path.exists(sock):
            return sock
    return None

def send_mpv_command(command_dict):
    """Send JSON IPC command to mpv socket."""
    if not os.path.exists(SOCKET_PATH):
        return False, "mpv socket not found"
    
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(0.3)
            s.connect(SOCKET_PATH)
            msg = (json.dumps(command_dict) + "\n").encode("utf-8")
            s.sendall(msg)
            res = s.recv(1024).decode("utf-8")
            return True, res
    except Exception as e:
        return False, str(e)

def check_should_freeze():
    """
    Check if any application is maximized or fullscreen on any active workspace.
    """
    try:
        monitors_raw = subprocess.check_output(["hyprctl", "monitors", "-j"], stderr=subprocess.DEVNULL)
        monitors = json.loads(monitors_raw.decode("utf-8"))
        active_ws_ids = {m["activeWorkspace"]["id"] for m in monitors if "activeWorkspace" in m}
        
        all_dpms_off = all(not m.get("dpmsStatus", True) for m in monitors)
        if all_dpms_off:
            return True, "All monitors DPMS off"

        # Check active window directly
        try:
            active_win_raw = subprocess.check_output(["hyprctl", "activewindow", "-j"], stderr=subprocess.DEVNULL)
            active_win = json.loads(active_win_raw.decode("utf-8"))
            if active_win and active_win.get("fullscreen", 0) > 0:
                return True, f"Active window '{active_win.get('class', 'unknown')}' is maximized/fullscreen"
        except Exception:
            pass

        # Check clients on active workspaces
        clients_raw = subprocess.check_output(["hyprctl", "clients", "-j"], stderr=subprocess.DEVNULL)
        clients = json.loads(clients_raw.decode("utf-8"))
        for c in clients:
            ws_id = c.get("workspace", {}).get("id")
            if ws_id in active_ws_ids:
                if c.get("fullscreen", 0) > 0:
                    return True, f"Window '{c.get('class', 'unknown')}' on workspace {ws_id} is maximized/fullscreen"

        return False, "No maximized/fullscreen windows on active workspaces"
    except Exception as e:
        return False, f"Check error: {e}"

class FreezeDaemon:
    def __init__(self):
        self.is_paused = False
        self.running = True

    def set_pause(self, pause_state, reason=""):
        if self.is_paused == pause_state:
            return
        
        success, _ = send_mpv_command({"command": ["set_property", "pause", pause_state]})
        if success:
            self.is_paused = pause_state
            state_str = "PAUSED (frozen)" if pause_state else "RESUMED (playing)"
            logging.info(f"Live wallpaper {state_str}: {reason}")

    def update_state(self):
        should_pause, reason = check_should_freeze()
        self.set_pause(should_pause, reason)

    def run(self):
        logging.info("Live wallpaper freeze daemon started.")
        self.update_state()

        while self.running:
            hypr_sock_path = get_hyprland_socket()
            if not hypr_sock_path:
                time.sleep(2)
                continue

            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as hypr_sock:
                    hypr_sock.connect(hypr_sock_path)
                    logging.info(f"Connected to Hyprland event socket: {hypr_sock_path}")
                    buffer = ""

                    while self.running:
                        r, _, _ = select.select([hypr_sock], [], [], 3.0)
                        if not r:
                            self.update_state()
                            continue

                        data = hypr_sock.recv(4096).decode("utf-8", errors="ignore")
                        if not data:
                            logging.warning("Hyprland socket disconnected, reconnecting...")
                            break

                        buffer += data
                        lines = buffer.split("\n")
                        buffer = lines.pop()

                        relevant_event = False
                        for line in lines:
                            line = line.strip()
                            if not line:
                                continue
                            
                            event_name = line.split(">>")[0] if ">>" in line else line
                            if event_name in (
                                "fullscreen",
                                "workspace",
                                "focusedmon",
                                "activewindow",
                                "openwindow",
                                "closewindow",
                                "changefloatingmode",
                                "movewindow",
                                "dpms"
                            ):
                                relevant_event = True
                                break

                        if relevant_event:
                            self.update_state()

            except (ConnectionRefusedError, FileNotFoundError, socket.error) as e:
                time.sleep(1.0)
            except Exception as e:
                time.sleep(1.0)

def main():
    daemon = FreezeDaemon()

    def handle_sig(sig, frame):
        daemon.running = False
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_sig)
    signal.signal(signal.SIGTERM, handle_sig)

    daemon.run()

if __name__ == "__main__":
    main()
