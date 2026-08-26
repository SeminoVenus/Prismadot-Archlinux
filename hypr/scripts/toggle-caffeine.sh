#!/usr/bin/env bash
# Caffeine / Manual Idle Lock Blocker Script

FLAG_FILE="$HOME/.cache/caffeine_active"

if [ -f "$FLAG_FILE" ]; then
    # Disable Caffeine mode -> Resume hypridle
    rm -f "$FLAG_FILE"
    pkill -CONT hypridle 2>/dev/null
    notify-send -u low -i coffee "Caffeine Mode OFF" "Auto-lock and idle screen dimming restored."
else
    # Enable Caffeine mode -> Pause hypridle
    mkdir -p "$(dirname "$FLAG_FILE")"
    touch "$FLAG_FILE"
    pkill -STOP hypridle 2>/dev/null
    notify-send -u normal -i coffee "Caffeine Mode ON" "Idle auto-lock is manually blocked."
fi

# (waybar disabled - quickshell bar polls caffeine state directly)
