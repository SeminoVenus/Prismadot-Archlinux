#!/bin/bash
STATE_FILE="$HOME/.cache/disable_live_wallpaper"

if [ -f "$STATE_FILE" ]; then
    rm -f "$STATE_FILE"
    
    # If we are currently on a static image, but we want to turn live wallpaper ON,
    # we should switch back to the last known video wallpaper if it exists.
    type=$(cat ~/.cache/current_wallpaper_type 2>/dev/null)
    if [ "$type" == "image" ] && [ -f "$HOME/.cache/last_live_wallpaper" ]; then
        last_vid=$(cat "$HOME/.cache/last_live_wallpaper")
        if [ -f "$last_vid" ]; then
            echo "$last_vid" > ~/.cache/current_wallpaper
            echo "video" > ~/.cache/current_wallpaper_type
            echo "$last_vid" > ~/.config/hypr/current_wallpaper
        fi
    fi
else
    touch "$STATE_FILE"
fi

# Apply immediately
~/.config/hypr/scripts/restore-wallpaper.sh >/dev/null 2>&1 &
disown
