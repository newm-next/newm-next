# Look and feel

At this point you're wondering how you can customize the appearance of applications in newm.
Here's some help.
## GTK settings

For this purpose, and for any command that does not need to remain listening, with newm we can write a function your config file that will be executed every time the newm configuration is restarted. The function is named `on_reconfigure`.

For defining a desktop theme and icons theme (among other things) we use [gsettings](https://wiki.gnome.org/HowDoI/GSettings). The implementation is as follows:

```python
def on_reconfigure():
    gnome_schema = 'org.gnome.desktop.interface'
    wm_service_extra_config = (
        f"gsettings set {gnome_schema} gtk-theme 'theme'",  # change to the theme of your choice
        f"gsettings set {gnome_schema} icon-theme 'icon'",  # change to the icon of your choice
        f"gsettings set {gnome_schema} cursor-theme 'cursors'",  # change to the cursor of your choice
        f"gsettings set {gnome_schema} font-name 'font'",  # change to the font of your choice
    )

    for config in wm_service_extra_config:
        config = f"{config} &"
        os.system(config)
```

Personally I like to add some extra settings(jbuchermn's personal config):

```python
def on_reconfigure():
    gnome_schema = 'org.gnome.desktop.interface'
    gnome_peripheral = 'org.gnome.desktop.peripherals'
    wm_service_extra_config = (
        f"gsettings set {gnome_schema} gtk-theme 'Sweet-Dark-v40'",
        f"gsettings set {gnome_schema} icon-theme 'candy-icons'",
        f"gsettings set {gnome_schema} cursor-theme 'Sweet-cursors'",
        f"gsettings set {gnome_schema} font-name 'Lucida MAC 11'",
        f"gsettings set {gnome_peripheral}.keyboard repeat-interval 30",
        f"gsettings set {gnome_peripheral}.keyboard delay 500",
        f"gsettings set {gnome_peripheral}.mouse natural-scroll false",
        f"gsettings set {gnome_peripheral}.mouse speed 0.0",
        f"gsettings set {gnome_peripheral}.mouse accel-profile 'default'",
        "gsettings set org.gnome.desktop.wm.preferences button-layout :",
    )

    for config in wm_service_extra_config:
        config = f"{config} &"
        os.system(config)
```

## Windows and animations

Shadows, borders and the movement of windows, with everything at once:

```python
anim_time = .4
anim_curve = 'snappy'  # or 'spring', 'ease-out', 'ease-in-out', 'linear'

view = {
    'corner_radius': 12,
    'padding': 8,
    'shadow': {'size': 20, 'offset': (0, 6), 'color': '#000000a0'},
}

focus = {
    'width': 2,
    'gradient': {'primary': '#5cc8c0ff', 'secondary': '#a070ffff', 'angle': 45},
}
```

Windows made of jelly:

```python
anim_time = .5
anim_curve = 'jelly'
anim_squash = .06  # 0 to not deform them
```

`anim_curve` also takes four numbers, as designed on [cubic-bezier.com](https://cubic-bezier.com), or any function from 0..1 to 0..1. A new action
interrupts a running animation, so longer ones do not slow you down.

No shadow for some windows (see `rules` in [config](./config.md)):

```python
def rules(view):
    if view.app_id == "mpv":
        return {'shadow': False}

view = {'rules': rules}
```

When a window gets its new size during an animation, its old contents blend into the new ones (`pywm = {'resize_blend_time': .15}`, `0` to
disable). Some applications wait before they redraw, for kitty add `resize_debounce_time 0 0` to `kitty.conf`.

As plain as possible, also saves some work for the GPU: `anim_curve = 'linear'` and `view = {'shadow': {'enabled': False}}`.

### Living borders

Two effects for the border of the focused window, both off by default. They work on their own or together, and can be changed without a restart
(`newm-cmd update-config`).

| `loop` | `reactive` |
| --- | --- |
| ![The gradient turns around the window](./images/border-loop.gif) | ![The border lights up next to the cursor](./images/border-reactive.gif) |
| The gradient turns all the time | The border lights up where the cursor gets close to it |

```python
focus = {
    'width': 2,
    'gradient': {
        'primary': '#5cc8c0ff', 'secondary': '#a070ffff', 'angle': 45,
        'loop': True,
        'loop_time': 6,            # seconds for a whole turn, below 0 the other way round
    },
    'reactive': True,
    'reactive_distance': 200,      # pixels from which on it lights up
    'reactive_strength': 1,        # 0.5 is subtle, 2 a lot
}
```

- `loop` belongs into `gradient` and needs one, `reactive` belongs into `focus` and works with a plain `color` as well.
- The gradient also turns by half when another window is focused, `'turn': 0` in `gradient` disables that.
- Only the border is drawn again, about 30 times per second for `loop`, and only while the cursor moves close to it for `reactive`. `loop` pauses after
  two minutes without any input, and while the screen is locked. It still needs some power, so leave it off if every minute on battery counts.
- `reactive` needs an up to date pywm: `newm-update` takes care of it.

## The wall

Moving to a window which is more than one screen away, the camera pulls back, flies over what is in between and dives in again
(`camera = {'enabled': False}` to disable). It looks best with a wallpaper far away behind the wall:

```python
background = {'path': "/path/to/wallpaper.jpg", 'depth': 1.}
```

### Blocks

Handle several windows as one, and arrange them on the wall: [Blocks](./blocks.md) explains how, and how to change their look.

## Configure Bar

### newm shell

Bar, launcher, notifications and lock screen in one, optionally set up by the installer. See its [README](../shell/README.md) for the settings and how to change it.

### Native bar

newm has a built-in bar, whose main feature is simplicity. Here is a configuration that might be to your liking:

```python
import os
import pwd
import time
import psutil  #install
from subprocess import check_output
# the imports can be placed at the top of your configuration file

# install nmcli
ssid = "nmcli -t -f active,ssid dev wifi | egrep '^sí'\
    | cut -d\\: -f2"

# install brightnessctl
brightness = "brightnessctl i | grep 'Current' | cut -d\\( -f2"

volume = "awk -F\"[][]\" '/Left:/ { print $2 }' <(amixer sget Master)"


def get_nw():
    # Change for your interface
    ifdevice = "wlan0"
    ip = ""
    try:
        ip = psutil.net_if_addrs()[ifdevice][0].address
    except Exception:
        ip = "-/-"
    ssid_string = check_output(ssid, shell=True).decode("utf-8")
    return f"  {ifdevice}: {ssid_string[:-1]} / {ip}"


style = {
    'enabled': True,
    'font': 'JetBrainsMono Nerd Font',
    'font_size': 15,
    'height': 20,
}

panels = {
    'top_bar': {'native': {**style, 'texts': lambda: [
        pwd.getpwuid(os.getuid())[0],
        f" {psutil.cpu_percent(interval=1)}",
        f" {psutil.virtual_memory().percent}%",
        f"/ {psutil.disk_usage('/').percent}%\
            /home {psutil.disk_usage('/home').percent}%"
    ]}},
    'bottom_bar': {'native': {**style, 'texts': lambda: [
        f'{psutil.sensors_battery().percent} \
            {"↑" if psutil.sensors_battery().power_plugged else "↓"}',
        f' {check_output(brightness, shell=True).decode("utf-8")[:-2]}',
        f'墳 {check_output(volume, shell=True).decode("utf-8")[:-1]}',
        get_nw(),
        f' {time.strftime("%c")}'
    ]}}
}
```

note: If you have any other native bar settings add them to this file and make a pr

### Another bar

Maybe the native bar doesn't meet your needs or you need more interactivity or just want to have a tray on the bar.
Whatever the reason you don't want the native bar, newm can disable it and replace it with the one of your choice. In this case I will use waybar but you could use any bar, in any case you can copy the following and adapt it to your needs:

```python
# Started, and restarted if necessary, by newm. The native bars are off unless enabled
panels = {
    'bar': {'cmd': "waybar"},
}
```
(end)
