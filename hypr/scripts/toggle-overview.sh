#!/usr/bin/env bash
# Quickshell Overview Toggle Script

if pgrep -f "quickshell.*overview" >/dev/null; then
    pkill -f "quickshell.*overview"
else
    quickshell -p "$HOME/.config/quickshell/overview" &
fi
