#!/bin/bash
# Wallpaper Switch Pipeline — runs detached via setsid from live-wallpaper-yazi.sh
# Reads the wallpaper path from /tmp/.wallpaper_selection

wallpaper=$(cat /tmp/.wallpaper_selection 2>/dev/null)
ext=$(cat /tmp/.wallpaper_ext 2>/dev/null)
rm -f /tmp/.wallpaper_selection /tmp/.wallpaper_ext

[ -z "$wallpaper" ] && exit 1
[ ! -f "$wallpaper" ] && exit 1

wallpaper_frame="$HOME/.cache/wallpaper_frame.png"
mkdir -p "$HOME/.cache"

# =========================================================================
# CINEMATIC TRANSITION POOL
# Each transition is: "type|duration|extra_args"
# =========================================================================
transitions=(
    "wipe|1.5|--transition-angle 45 --transition-bezier 0.16,1,0.3,1"
    "wipe|1.5|--transition-angle 135 --transition-bezier 0.16,1,0.3,1"
    "wipe|1.5|--transition-angle 315 --transition-bezier 0.16,1,0.3,1"
    "wipe|1.5|--transition-angle 225 --transition-bezier 0.16,1,0.3,1"
    "wave|1.8|--transition-angle 45 --transition-wave 40,40 --transition-bezier 0.25,1,0.5,1"
    "wave|1.8|--transition-angle 135 --transition-wave 30,30 --transition-bezier 0.25,1,0.5,1"
    "wave|1.8|--transition-angle 0 --transition-wave 50,20 --transition-bezier 0.25,1,0.5,1"
    "grow|1.4|--transition-pos center --transition-bezier 0.22,1,0.36,1"
    "grow|1.4|--transition-pos top-left --transition-bezier 0.22,1,0.36,1"
    "grow|1.4|--transition-pos bottom-right --transition-bezier 0.22,1,0.36,1"
    "grow|1.4|--transition-pos 0.5,0.0 --transition-bezier 0.22,1,0.36,1"
    "outer|1.6|--transition-pos center --transition-bezier 0.16,1,0.3,1"
    "outer|1.6|--transition-pos 0.5,0.0 --transition-bezier 0.16,1,0.3,1"
    "fade|1.2|--transition-bezier 0.4,0,0.2,1"
    "center|1.4|--transition-bezier 0.22,1,0.36,1"
    "any|1.4|--transition-bezier 0.22,1,0.36,1"
)

# Pick a random transition from the pool
idx=$(( RANDOM % ${#transitions[@]} ))
chosen="${transitions[$idx]}"

IFS='|' read -r t_type t_duration t_extra <<< "$chosen"

run_transition() {
    local image="$1"
    # shellcheck disable=SC2086
    awww img "$image" \
        --transition-type "$t_type" \
        --transition-duration "$t_duration" \
        --transition-fps 60 \
        $t_extra >/dev/null 2>&1 || true
}

if [[ "$ext" == "mp4" || "$ext" == "webm" || "$ext" == "mkv" || "$ext" == "mov" || "$ext" == "avi" || "$ext" == "flv" ]]; then

    # 1. Kill mpvpaper FIRST so the wallpaper layer is free for the transition
    pkill -9 -x mpvpaper >/dev/null 2>&1 || true
    rm -f /tmp/mpvpaper.sock
    sleep 0.15

    # 2. Extract a snapshot frame from the video
    ffmpeg -y -ss 00:00:01 -i "$wallpaper" -frames:v 1 "$wallpaper_frame" -loglevel quiet 2>/dev/null || \
    ffmpeg -y -i "$wallpaper" -frames:v 1 "$wallpaper_frame" -loglevel quiet 2>/dev/null

    # 3. Ensure awww-daemon is running for the transition
    if ! pgrep -x "awww-daemon" >/dev/null 2>&1; then
        awww-daemon &
        sleep 0.3
    fi

    # 4. Run the randomly-selected cinematic transition
    run_transition "$wallpaper_frame"

    # 5. Generate & apply dynamic color scheme while transition animates
    matugen image "$wallpaper_frame" --source-color-index 0 >/dev/null 2>&1 || true
    wal -i "$wallpaper_frame" -n -q >/dev/null 2>&1 || true
    "$HOME/.config/hypr/scripts/apply-wallpaper-colors.sh" "$wallpaper_frame" >/dev/null 2>&1 || true

    # 6. Wait for transition to complete, then start mpvpaper with live video (if enabled)
    sleep "$t_duration"
    if [ ! -f "$HOME/.cache/disable_live_wallpaper" ]; then
        setsid mpvpaper -p -a MAX -o "no-audio loop hwdec=auto --profile=fast --input-ipc-server=/tmp/mpvpaper.sock" "*" "$wallpaper" </dev/null >/dev/null 2>&1 &

        # 7. Remove awww-daemon once mpvpaper has rendered its first frame
        sleep 0.5
        pkill -x awww-daemon >/dev/null 2>&1 || true

        # 8. Start freeze daemon for maximized windows
        if ! pgrep -f "live-wallpaper-freeze-daemon.py" >/dev/null 2>&1; then
            setsid python3 "$HOME/.config/hypr/scripts/live-wallpaper-freeze-daemon.py" </dev/null >/dev/null 2>&1 &
        fi
    fi

    # 9. Save state
    echo "$wallpaper" > ~/.cache/current_wallpaper
    echo "video" > ~/.cache/current_wallpaper_type
    echo "$wallpaper" > ~/.config/hypr/current_wallpaper
    echo "$wallpaper" > ~/.cache/last_live_wallpaper

else
    # === Static Image Mode ===
    pkill -9 -x mpvpaper >/dev/null 2>&1 || true
    pkill -f live-wallpaper-freeze-daemon >/dev/null 2>&1 || true
    rm -f /tmp/mpvpaper.sock

    cp "$wallpaper" "$wallpaper_frame"

    if ! pgrep -x "awww-daemon" >/dev/null 2>&1; then
        awww-daemon &
        sleep 0.3
    fi

    run_transition "$wallpaper"

    matugen image "$wallpaper_frame" --source-color-index 0 >/dev/null 2>&1 || true
    wal -i "$wallpaper_frame" -n -q >/dev/null 2>&1 || true
    "$HOME/.config/hypr/scripts/apply-wallpaper-colors.sh" "$wallpaper_frame" >/dev/null 2>&1 || true

    echo "$wallpaper" > ~/.cache/current_wallpaper
    echo "image" > ~/.cache/current_wallpaper_type
    echo "$wallpaper" > ~/.config/hypr/current_wallpaper
fi
