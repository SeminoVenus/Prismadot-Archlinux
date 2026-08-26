#!/bin/bash

wallpaper=$(cat ~/.cache/current_wallpaper 2>/dev/null || cat ~/.config/hypr/current_wallpaper 2>/dev/null)
type=$(cat ~/.cache/current_wallpaper_type 2>/dev/null)

[ -z "$wallpaper" ] && exit 0
[ ! -f "$wallpaper" ] && exit 0

ext="${wallpaper##*.}"
ext=$(echo "$ext" | tr '[:upper:]' '[:lower:]')

if [[ "$type" == "video" ]] || [[ "$ext" == "mp4" || "$ext" == "webm" || "$ext" == "mkv" || "$ext" == "mov" || "$ext" == "avi" || "$ext" == "flv" ]]; then
    if [ -f "$HOME/.cache/disable_live_wallpaper" ]; then
        # Forced static mode
        pkill -9 -f mpvpaper >/dev/null 2>&1 || true
        pkill -f live-wallpaper-freeze-daemon >/dev/null 2>&1 || true
        rm -f /tmp/mpvpaper.sock
        if ! pgrep -x "awww-daemon" >/dev/null 2>&1; then
            setsid awww-daemon </dev/null >/dev/null 2>&1 &
            sleep 0.3
        fi
        if command -v awww >/dev/null 2>&1; then
            awww img "$HOME/.cache/wallpaper_frame.png" --transition-type none >/dev/null 2>&1 || true
        fi
    else
        # Normal video mode
        # Kill any static wallpaper daemons so they don't cover the video
        pkill -x awww-daemon >/dev/null 2>&1 || true
        pkill -x hyprpaper >/dev/null 2>&1 || true
        pkill -9 -f mpvpaper >/dev/null 2>&1 || true
        rm -f /tmp/mpvpaper.sock
        sleep 0.2

        # Start mpvpaper in detached session
        setsid mpvpaper -p -a MAX -o "no-audio loop hwdec=auto --profile=fast --input-ipc-server=/tmp/mpvpaper.sock" "*" "$wallpaper" </dev/null >/dev/null 2>&1 &

        # Start auto-freeze daemon for maximized windows
        if ! pgrep -f "live-wallpaper-freeze-daemon.py" >/dev/null 2>&1; then
            setsid python3 "$HOME/.config/hypr/scripts/live-wallpaper-freeze-daemon.py" </dev/null >/dev/null 2>&1 &
        fi
    fi
else
    # Static wallpaper mode
    pkill -9 -f mpvpaper >/dev/null 2>&1 || true
    pkill -f live-wallpaper-freeze-daemon >/dev/null 2>&1 || true
    rm -f /tmp/mpvpaper.sock

    # Start awww-daemon if not running
    if ! pgrep -x "awww-daemon" >/dev/null 2>&1; then
        setsid awww-daemon </dev/null >/dev/null 2>&1 &
        sleep 0.3
    fi

    if command -v awww >/dev/null 2>&1; then
        awww img "$wallpaper" --transition-type none >/dev/null 2>&1 || true
    fi
fi
