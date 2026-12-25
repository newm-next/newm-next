# newm configuration, written by the installer (@DATE@) - it is yours now, updates do not touch it.
# All options: https://github.com/newm-next/newm-next/blob/master/doc/config.md
# Super+Shift+C applies changes.
import os
import subprocess

from newm.helper import BacklightManager

terminal = "@TERMINAL@"
terminal_run = "@TERMINAL_RUN@"  # .. followed by the command to run in it


def run(cmd):
    subprocess.Popen(cmd, shell=True, start_new_session=True)


pywm = {
    'enable_xwayland': True,
    'xkb_layout': "@XKB_LAYOUT@",
    'xkb_variant': "@XKB_VARIANT@",
    # 'xkb_options': "caps:escape",
}

# Outputs are placed automatically unless configured, e.g.
# outputs = [{'name': "eDP-1", 'scale': 1.5, 'pos_x': 0, 'pos_y': 0}]

background = {'path': "@WALLPAPER@", 'depth': 1.}
anim_time = .4
anim_curve = 'snappy'  # or 'jelly', 'spring', 'ease-out', 'ease-in-out', 'linear'

view = {
    'corner_radius': 12,
    'shadow': {'enabled': True, 'size': 14, 'offset': (0, 4), 'color': "#00000090"},
}

# Around the window in use
focus = {
    'color': "#5cc8c0cc",
    # 'gradient': {'primary': "#5cc8c0ff", 'secondary': "#a070ffff", 'angle': 45, 'loop': False},  # 'loop': True turns it all the time
    # 'reactive': False,  # True to have the border light up where the cursor gets close
}
blend_time = .5

# Only a password unlocks the screen, not "newm-cmd unlock"
enable_unlock_command = False

backlight_manager = BacklightManager(anim_time=.3)
synchronous_update = backlight_manager.update
energy = {
    'idle_times': [300, 600, 1800],  # seconds until dim, lock, suspend
    'idle_callback': backlight_manager.callback,
}


def common_key_bindings(layout):
    return [
        ("L-Return", lambda: run(terminal)),
        ("L-q", layout.close_focused_view),
        ("L-f", layout.toggle_fullscreen),
        ("L-v", layout.toggle_focused_view_floating),
        ("L-", layout.toggle_overview),  # Super on its own

        ("L-h", lambda: layout.move(-1, 0)), ("L-Left", lambda: layout.move(-1, 0)),
        ("L-j", lambda: layout.move(0, 1)), ("L-Down", lambda: layout.move(0, 1)),
        ("L-k", lambda: layout.move(0, -1)), ("L-Up", lambda: layout.move(0, -1)),
        ("L-l", lambda: layout.move(1, 0)), ("L-Right", lambda: layout.move(1, 0)),
        ("L-Tab", lambda: layout.move_next_view(1)),
        ("L-g", lambda: layout.group_focused_view()),  # A block of its own
        ("L-G", lambda: layout.dissolve_focused_block()),
        ("L-z", lambda: layout.go_to_next_block()),

        ("L-H", lambda: layout.move_focused_view(-1, 0)), ("L-S-Left", lambda: layout.move_focused_view(-1, 0)),
        ("L-J", lambda: layout.move_focused_view(0, 1)), ("L-S-Down", lambda: layout.move_focused_view(0, 1)),
        ("L-K", lambda: layout.move_focused_view(0, -1)), ("L-S-Up", lambda: layout.move_focused_view(0, -1)),
        ("L-L", lambda: layout.move_focused_view(1, 0)), ("L-S-Right", lambda: layout.move_focused_view(1, 0)),

        ("L-C-h", lambda: layout.resize_focused_view(-1, 0)), ("L-C-Left", lambda: layout.resize_focused_view(-1, 0)),
        ("L-C-j", lambda: layout.resize_focused_view(0, 1)), ("L-C-Down", lambda: layout.resize_focused_view(0, 1)),
        ("L-C-k", lambda: layout.resize_focused_view(0, -1)), ("L-C-Up", lambda: layout.resize_focused_view(0, -1)),
        ("L-C-l", lambda: layout.resize_focused_view(1, 0)), ("L-C-Right", lambda: layout.resize_focused_view(1, 0)),

        ("L-u", lambda: layout.basic_scale(1)),
        ("L-n", lambda: layout.basic_scale(-1)),

        ("L-p", lambda: layout.ensure_locked()),
        ("L-C", layout.update_config),
        ("L-P", layout.terminate),
    ]

