local vars = require("variables")
local fn   = require("utils.functions")

hl.on("hyprland.start", function()
    -- DBus & Portal Activation Environment for OBS Screen Capture
    hl.exec_cmd("sh -c 'dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP=Hyprland && systemctl --user import-environment WAYLAND_DISPLAY XDG_CURRENT_DESKTOP && sleep 1 && systemctl --user restart plasma-xdg-desktop-portal-kde xdg-desktop-portal-hyprland xdg-desktop-portal'")

    -- Keyring and auth
    hl.exec_cmd("gnome-keyring-daemon --start --components=secrets")
    hl.exec_cmd("/usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1")

    -- Clipboard history
    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")

    -- Auto delete trash 30 days old
    hl.exec_cmd("trash-empty 30")

    -- Cursors
    hl.exec_cmd("hyprctl setcursor " .. vars.cursorTheme .. " " .. vars.cursorSize)
    hl.exec_cmd("gsettings set org.gnome.desktop.interface cursor-theme " .. vars.cursorTheme)
    hl.exec_cmd("gsettings set org.gnome.desktop.interface cursor-size " .. vars.cursorSize)
    hl.exec_cmd("gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark'")
    hl.exec_cmd("gsettings set org.gnome.desktop.interface gtk-theme 'Adwaita-dark'")

    -- Location provider and night light
    hl.exec_cmd("/usr/lib/geoclue-2.0/demos/agent")
    hl.exec_cmd("sleep 1 && gammastep")

    -- Forward bluetooth media commands to MPRIS
    hl.exec_cmd("mpris-proxy")

    -- Quickshell Bar & Music Drawer (waybar disabled, quickshell bar handles everything)
    -- hl.exec_cmd("waybar")
    hl.exec_cmd("quickshell -p ~/.config/quickshell/vertical-bar")
    hl.exec_cmd("tide-island")
    hl.exec_cmd("quickshell -p ~/.config/quickshell/music-player")
    -- Wallpaper Restore & Colors (Handles both live video and static images)
    hl.exec_cmd("~/.config/hypr/scripts/restore-wallpaper.sh")
    hl.exec_cmd("~/.config/hypr/scripts/apply-wallpaper-colors.sh")
    hl.exec_cmd("hypridle")
    hl.exec_cmd("qs -c overview")
    hl.exec_cmd("swaync")
    hl.exec_cmd("swayosd-server")

    -- Start shell
    hl.exec_cmd("caelestia shell -d")
end)

-- Resizer listeners
local function apply_resizer_rules(win)
    local float_center = {
        hl.dsp.window.float({ action = "on", window = win }),
        hl.dsp.window.center({ window = win }),
    }
    local pip_actions = fn.move_actions(win) or {}

    -- Bitwarden
    fn.resizer(win, "Bitwarden", 20, 54, float_center, true, "class")                                       -- Native app
    fn.resizer(win, "^Extension: %(Bitwarden Password Manager%) %- Bitwarden", 20, 54, float_center, false) -- Firefox
    fn.resizer(win, "nngceckbapebfimnlniiiahkandclblb", 20, 54, float_center, true, "class")                -- Chromium

    -- Picture in picture
    fn.resizer(win, "Picture[- ]in[- ][Pp]icture", 0, 0, pip_actions, false)
end

hl.on("window.title", apply_resizer_rules)
hl.on("window.open", apply_resizer_rules)
