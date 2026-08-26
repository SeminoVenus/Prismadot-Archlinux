#!/usr/bin/env bash
# Toggle Song Preview Script

if pgrep -f "python3.*song-preview.py" >/dev/null; then
    pkill -f "python3.*song-preview.py"
else
    WAYLAND_DISPLAY=wayland-1 python3 "$HOME/.config/hypr/scripts/song-preview.py" &
fi
