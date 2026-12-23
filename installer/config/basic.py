
import pwd
import time

# These have to be started in a terminal which stays in the process started and gets the keyboard while locked
panels = {
    'lock': {'cmd': "@PANEL_RUN@ @BIN@/newm-panel-basic lock"},
    'launcher': {'cmd': "@PANEL_RUN@ @BIN@/newm-panel-basic launcher"},
    'top_bar': {'native': {
        'enabled': True, 'font': "monospace",
        'texts': lambda: [pwd.getpwuid(os.getuid())[0], time.strftime("%c")],
    }},
    'bottom_bar': {'native': {'enabled': True, 'font': "monospace", 'texts': lambda: ["newm-next"]}},
}


def key_bindings(layout):
    return common_key_bindings(layout) + [
        ("L-space", layout.enter_launcher_overlay),
        ("XF86AudioRaiseVolume", lambda: run("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+")),
        ("XF86AudioLowerVolume", lambda: run("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-")),
        ("XF86AudioMute", lambda: run("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle")),
        ("XF86MonBrightnessUp", lambda: backlight_manager.set(backlight_manager.get() + .05)),
        ("XF86MonBrightnessDown", lambda: backlight_manager.set(backlight_manager.get() - .05)),
    ]
