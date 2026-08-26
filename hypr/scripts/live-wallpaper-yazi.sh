#!/bin/bash

WALLPAPER_DIR="${WALLPAPER_ENGINE_DIR:-$HOME/Videos/WallpaperEngine}"

cd "$WALLPAPER_DIR" || exit

rm -f /tmp/wallpaper.txt

yazi --chooser-file /tmp/wallpaper.txt

if [ -f /tmp/wallpaper.txt ]; then
    wallpaper=$(realpath "$(cat /tmp/wallpaper.txt)")
    rm -f /tmp/wallpaper.txt

    if [ ! -f "$wallpaper" ]; then
        kill $PPID 2>/dev/null || true
        exit 0
    fi

    ext="${wallpaper##*.}"
    ext=$(echo "$ext" | tr '[:upper:]' '[:lower:]')

    # Write the selected wallpaper path to a temp file for the detached pipeline
    echo "$wallpaper" > /tmp/.wallpaper_selection
    echo "$ext" > /tmp/.wallpaper_ext

    # Spawn the entire pipeline in a fully detached session so it survives terminal close.
    # IMPORTANT: We pass the wallpaper path via file, not via bash -c string,
    # to avoid pkill -f matching "mpvpaper" in the bash -c arguments and self-killing.
    setsid bash "$HOME/.config/hypr/scripts/wallpaper-switch-pipeline.sh" </dev/null >/dev/null 2>&1 &

    # Close the terminal — the pipeline survives via setsid
    sleep 0.1
    kill $PPID 2>/dev/null || true
fi
