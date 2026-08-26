#!/usr/bin/env bash
# Dynamic Color Scheme Generator from Wallpaper
# Updates Rofi, Hyprland window borders, Quickshell, CAVA, and wallpaper-cava dynamically.

WALLPAPER_PATH="$1"

if [ -z "$WALLPAPER_PATH" ] || [ ! -f "$WALLPAPER_PATH" ]; then
    STATE_FILE="$HOME/.config/hypr/current_wallpaper"
    if [ -f "$STATE_FILE" ]; then
        WALLPAPER_PATH=$(cat "$STATE_FILE")
    fi
fi

if [ -z "$WALLPAPER_PATH" ] || [ ! -f "$WALLPAPER_PATH" ]; then
    exit 0
fi

# Run pywal color extraction silently
wal -i "$WALLPAPER_PATH" -n -q 2>/dev/null || true

WAL_JSON="$HOME/.cache/wal/colors.json"
if [ ! -f "$WAL_JSON" ]; then
    exit 0
fi

BG=$(jq -r '.special.background' "$WAL_JSON")
FG=$(jq -r '.special.foreground' "$WAL_JSON")
ACCENT=$(jq -r '.colors.color4' "$WAL_JSON")
ACCENT2=$(jq -r '.colors.color6' "$WAL_JSON")
COLOR1=$(jq -r '.colors.color1' "$WAL_JSON")
COLOR2=$(jq -r '.colors.color2' "$WAL_JSON")
COLOR3=$(jq -r '.colors.color3' "$WAL_JSON")
COLOR5=$(jq -r '.colors.color5' "$WAL_JSON")

# Strip '#' for hex colors
BG_HEX=$(echo "$BG" | tr -d '#')
FG_HEX=$(echo "$FG" | tr -d '#')
ACCENT_HEX=$(echo "$ACCENT" | tr -d '#')
ACCENT2_HEX=$(echo "$ACCENT2" | tr -d '#')
COLOR1_HEX=$(echo "$COLOR1" | tr -d '#')
COLOR2_HEX=$(echo "$COLOR2" | tr -d '#')
COLOR5_HEX=$(echo "$COLOR5" | tr -d '#')

# Convert hex to RGB for Rofi rgba
hex_to_rgb() {
    hex="$1"
    r=$(printf "%d" 0x${hex:0:2})
    g=$(printf "%d" 0x${hex:2:2})
    b=$(printf "%d" 0x${hex:4:2})
    echo "$r, $g, $b"
}

BG_RGB=$(hex_to_rgb "$BG_HEX")
ACCENT_RGB=$(hex_to_rgb "$ACCENT_HEX")

# 1. Update Rofi colors.rasi
cat <<EOF > "$HOME/.config/rofi/colors.rasi"
/* Dynamic Pywal Wallpaper Colors */
* {
    bg:            rgba($BG_RGB, 0.85);
    bg-alt:        rgba(30, 30, 46, 0.7);
    fg:            $FG;
    fg-alt:        #a6adc8;
    accent:        $ACCENT;
    selected:      rgba($ACCENT_RGB, 0.45);
    selected-fg:   #ffffff;
    border-col:    rgba($ACCENT_RGB, 0.7);
    urgent:        #f38ba8;
}
EOF

# 2. Update Hyprland Scheme current.lua (Dynamic Window Borders & Accents)
SCHEME_LUA="$HOME/.config/hypr/scheme/current.lua"
if [ -f "$SCHEME_LUA" ]; then
    sed -i "s/primary[ ]*=[ ]*\"[0-9a-fA-F]*\"/primary                         = \"$ACCENT_HEX\"/" "$SCHEME_LUA"
    sed -i "s/primaryContainer[ ]*=[ ]*\"[0-9a-fA-F]*\"/primaryContainer                = \"$COLOR2_HEX\"/" "$SCHEME_LUA"
    sed -i "s/secondary[ ]*=[ ]*\"[0-9a-fA-F]*\"/secondary                       = \"$COLOR5_HEX\"/" "$SCHEME_LUA"
    sed -i "s/surfaceTint[ ]*=[ ]*\"[0-9a-fA-F]*\"/surfaceTint                     = \"$ACCENT2_HEX\"/" "$SCHEME_LUA"
fi

# 3. Update Hyprland colors.lua
COLORS_LUA="$HOME/.config/hypr/hyprland/colors.lua"
cat <<EOF > "$COLORS_LUA"
hl.config({
    general = {
        col = {
            active_border   = "rgba(${ACCENT_HEX}ee) rgba(${ACCENT2_HEX}ee) 45deg",
            inactive_border = "rgba(161d1c33)",
        },
    },
    misc = {
        background_color = "rgba(${BG_HEX}FF)",
    },
})

hl.window_rule({
    match        = { pin = 1 },
    border_color = "rgba(${ACCENT_HEX}AA) rgba(${ACCENT2_HEX}77)",
})
EOF

# 4. Live Reload Hyprland to apply new dynamic border colors immediately
hyprctl reload 2>/dev/null || true

# 5. Update hyprquickpaper border_color in config.json
QUICKSHELL_CFG="$HOME/.config/quickshell/hyprquickpaper/config.json"
if [ -f "$QUICKSHELL_CFG" ]; then
    tmp=$(mktemp)
    jq --arg col "$ACCENT" '.border_color = $col' "$QUICKSHELL_CFG" > "$tmp" && mv "$tmp" "$QUICKSHELL_CFG"
fi

# 6. Update CAVA audio visualizer gradient colors dynamically
CAVA_CFG="$HOME/.config/cava/config"
if [ -f "$CAVA_CFG" ]; then
    C1=$(jq -r '.colors.color1' "$WAL_JSON")
    C2=$(jq -r '.colors.color2' "$WAL_JSON")
    C3=$(jq -r '.colors.color3' "$WAL_JSON")
    C4=$(jq -r '.colors.color4' "$WAL_JSON")
    C5=$(jq -r '.colors.color5' "$WAL_JSON")
    C6=$(jq -r '.colors.color6' "$WAL_JSON")
    C7=$(jq -r '.colors.color7' "$WAL_JSON")
    C8=$(jq -r '.colors.color8' "$WAL_JSON")

    sed -i "s/gradient_color_1 = .*/gradient_color_1 = '$C1'/" "$CAVA_CFG"
    sed -i "s/gradient_color_2 = .*/gradient_color_2 = '$C2'/" "$CAVA_CFG"
    sed -i "s/gradient_color_3 = .*/gradient_color_3 = '$C3'/" "$CAVA_CFG"
    sed -i "s/gradient_color_4 = .*/gradient_color_4 = '$C4'/" "$CAVA_CFG"
    sed -i "s/gradient_color_5 = .*/gradient_color_5 = '$C5'/" "$CAVA_CFG"
    sed -i "s/gradient_color_6 = .*/gradient_color_6 = '$C6'/" "$CAVA_CFG"
    sed -i "s/gradient_color_7 = .*/gradient_color_7 = '$C7'/" "$CAVA_CFG"
    sed -i "s/gradient_color_8 = .*/gradient_color_8 = '$C8'/" "$CAVA_CFG"

    # Signal CAVA to live-reload gradient without interrupting audio
    pkill -USR1 cava 2>/dev/null || true
fi

# 8. Broadcast dynamic terminal color sequences & reload bars
if [ -f "$HOME/.cache/wal/sequences" ]; then
    cat "$HOME/.cache/wal/sequences" 2>/dev/null || true
fi

pkill -SIGUSR2 waybar 2>/dev/null || true
swaync-client -rs 2>/dev/null || true
