# newm-next - the previous README

> This is the README as it was until December 2026, kept for its history and details. Parts of it are outdated, see the [current one](../README.md).

## Annoucment

Come talk to us on [discord](https://discord.gg/GnCsYRWtBq)!

[video couteresy of Audrick Yeu](https://www.youtube.com/watch?v=IkriZGyjoeU), used with permission.

## Current state

Unfortunately, the orignal author of newm, jbuchermn no longer has the time to maintain this project.

I have been contributing to this project( @Pandademic on github, if you need proof), and have decided to fork it here for the sake of keeping it alive and maintained.

This IS a fork, and is reflected as such in [./LICENSE](../LICENSE)


## Idea

**newm-next** is a Wayland compositor written with laptops and touchpads in mind. The idea is, instead of placing windows inside the small viewport (that is, the monitor) to arrange them along an arbitrarily large two-dimensional wall (generally without windows overlapping) and focus the compositors job on moving around along this wall efficiently and providing ways to the user to rearrange the wall such that they find the overall layout intuitive.

So, windows are placed on a two-dimensional grid of tiles taking either one by one, one by two, two by one, ... tiles of that grid. The compositor shows a one by one, two by two, ... view of that grid but scales the windows so they are usable on any zoom level (that is, zooming out the compositor actually changes the windows sizes). This makes for example switching between a couple of fullscreen applications very easy - place them in adjacent one by one tiles and have the compositor show a one by one view. And if you need to see them in parallel, zoom out. Then back in, and so on...

The basic commands therefore are navigation (left, right, top, bottom) and zoom-in and -out. These commands can be handled very intuitively on the touchpad (one- and two-finger gestures are reserved for interacting with the apps):

- Use three fingers to move around the wall
- Use four fingers to zoom out (move them upward) or in (downward)

To be able to arrange the windows in a useful manner, use

- `Logo` (default , unless configured otherwise) + one finger on the touchpad to move windows
- `Logo` (default , unless configured otherwise) + two fingers on the touchpad to change the extent of a window

To get a quick overview of all windows, just hit the `Logo` (default , unless configured otherwise) key.
Additionally with a quick 5-finger swipe a launcher panel can be opened.

These behaviours can (partly) be configured (see below for setup). By default (check [default_config.py](../newm/default_config.py)), the following key bindings (among others) are in place

- `Logo-hjkl`: Move around
- `Logo-un`: Scale
- `Logo-HJKL`: Move windows around
- `Logo-Ctrl-hjkl`: Resize windows
- `Logo-f`: Toggle a fullscreen view of the focused window (possibly resizing it)
- ...

Windows have shadows, smooth rounded corners and a border which might be a gradient, and they move like something with a weight - or like jelly.
See [Look and feel](./look_and_feel.md#windows-and-animations) to make it yours, or to turn it off.

Several windows belong together? Make them a [block](./blocks.md), and move it around the wall as a whole. It is the same keys as for windows, just
from further away.

## Roadmap

the current master branch is/was jbuchermn's 0.3 release, as a wip.

In honor of his efforts, the next release will be 0.4, built of from here.

Goals include:

- [ ] get the touchscreen patches to work with this version
- [x] hike to latest wlroots
- [x] MAYBE: fix up/update build system
- [x] investigate various bugs that have been filed
- [x] get newm to build without having ugly wlroots errors sometimes.



## Installing

### Arch Linux and derivatives

```sh
git clone https://github.com/newm-next/newm-next.git
cd newm-next
./install.sh
```

This asks for a terminal, the keyboard layout (QWERTY or AZERTY, or any other) and whether to install the [desktop shell](../shell/README.md),
and does the rest: system packages, newm and its Python dependencies in a directory of their own (`~/.local/share/newm`), a configuration
to start with, and an entry on the login screen. An existing configuration is only replaced if you say so, with a backup.

- `newm-update` updates newm, also needed when the system moves to a new version of Python
- `./install.sh uninstall` removes it again
- `./install.sh --help` lists the options to install without questions

To support another distribution, add its package names to [installer/distros](../installer/distros/arch.sh).

### Arch Linux, from the AUR

[Install on Arch linux](./install_Arch_Linux.md)

There is a AUR package, `newm-next-git`.

Someone told me that the PKGBUILD was faulty. It works but it needs some fixing.


### NixOS (NEEDS TO BE DONE, NOT WORKING)

flakes are probably the easiest way to do this.

```sh
nix build "github:newm-next/newm-next#newm-next"
./result/bin/start-newm -d
```

Note that this probably does not work outside nixOS. To fix OpenGL issues on other
linux distros using nix as a (secondary) package manager, see
[nixGL](https://github.com/guibou/nixGL). 

Known issues
-------------

PAM authentication appears to be broken in this setup.

### Installing with pip

[pywm-next](https://github.com/newm-next/pywm-next) is the  main dependency of newm-next. If all prerequisites are installed, the command:

```sh
pip3 install --user git+https://github.com/newm-next/pywm-next
```

should suffice (if meson fails with `No module named 'mesonbuild'`, e.g. on Arch, add `--no-build-isolation`). Additionally, unless configured otherwise, newm-next uses alacritty as its default terminal.

To install newm:

```sh
pip3 install --user git+https://github.com/newm-next/newm-next
```

Installing newm this way means it cannot be used as a login manager, as it can only be started by your current user (see below)

### Usage

Start newm using

```sh
start-newm -d
```

it will log to `$HOME/.cache/newm/newm_log`, if this file exists, it will move it to `$HOME/.cache/newm/newm_log.old.$year-$month-$day-$epoch`(the timestamps of its last edit)

you can use the `-d` flag for a more verbose, debug-y output.
you can use the `-c` flag to point it toward a config file.

## Configuration

### Setting up the config file and first example

Configuring is handled via Python and read from either `$HOME/.config/newm/config.py` or (lower precedence) `/etc/newm/config.py`. Take `default_config.py` as a basis; details on the possible keys are provided below.

The `default_config.py` file can be found in the [repo](../newm/default_config.py) or on your computer at `/usr/lib/pythonX.XX/site-packages/newm/default_config.py`

With the installer there already is one to start with. Otherwise copy it to `$HOME/.config/newm/config.py` and adjust, e.g. for a German HiDPI MacBook with a wallpaper placed in the home folder,

```py
import os
from pywm import (
    PYWM_MOD_LOGO,
    PYWM_MOD_ALT
)

def on_startup():
    os.system("waybar &")

def on_reconfigure():
    os.system("notify-send newm \"Reloaded configuration\" &")

panels = {
    'top_bar': {'native': {'enabled': False}},
    'bottom_bar': {'native': {'enabled': False}},
}

background = {
    'path': os.environ['HOME'] + '/wallpaper.jpg'
}

outputs = [
    { 'name': 'eDP-1', 'scale': 2. }
]

pywm = {
    'xkb_model': "macintosh",
    'xkb_layout': "de,de",
    'xkb_options': "caps:escape",
}
```

### Configuring

The configuration works by evaluating the python config file and extracting the variables which the file exports. So basically you can do whatever you please to provide the configuration values,
hence why certain config elements are callbacks. Some elements are hierarchical, to set these use Python dicts - e.g. for `x.y`:

```py
x = {
    'y': 2.0
}
```

The configuration can be dynamically updated (apart from a couple of fixed keys) using `Layout.update_config` (by default bound to `Mod+C`).

See [config](./config.md) for a documentation on all configurable values.

**BEWARE that functions (as in keybindings, `on_startup`, ...) are run synchronously in the compositor thread.**

### Troubleshooting: Touchpad

It is very much encouraged to use evdev, instead of python gestures (see [config](./config.md)), however these might not work right from the start. Try:

```
ls -al /dev/input/event*
evtest
```

This is a required prerequisite to use the python-side (smoother) gestures. C-side or DBus gestures do not require this.

As a side note, this is not necessary for a Wayland compositor in general as the devices can be accessed through `systemd-logind` or `seatd` or similar.
However the python `evdev` module does not allow instantiation given a file descriptor (only a path which it then opens itself),
so usage of that module would no longer be possible in this case (plus at first sight there is no easy way of getting that file descriptor to the 
Python side). Also `wlroots` (`libinput` in the backend) does not expose touchpads as what they are (`touch-down`, `touch-up`, `touch-motion` for any
number of parallel slots), but only as pointers (`motion` / `axis`), so gesture detection around `libinput`-events is not possible as well.

Therefore, we're stuck with the less secure (and a lot easier) way of using the group (probably) named `input`.

## Next steps

- [Tips and tricks](./tips_and_tricks.md)
- [Environment setup](./env_wayland.md)
- [Systemd integration](./systemd.md)
- [Look and feel](./look_and_feel.md)
- [Blocks: Arrange windows in groups](./blocks.md)
- [Desktop shell and how to customize it](../shell/README.md)

### Using newm-cmd

`newm-cmd` provides a way to interact with a running newm instance from command line:

- `newm-cmd inhibit-idle` prevents newm from going into idle states (dimming the screen)
- `newm-cmd update-config` reloads the configuration
- `newm-cmd config` prints the configuration
- `newm-cmd lock` locks the screen
- `newm-cmd open-virtual-output <name>` opens a new virtual output (see [newm-sidecar](https://github.com/jbuchermn/newm-sidecar))
- `newm-cmd close-virtual-output <name>` close a virtual output
- `newm-cmd clean` removes orphaned states, which can happen, but shouldn't (if you encounter the need for this, please file a bug)
- `newm-cmd debug` prints out some debug info on the current state of views
- `newm-cmd unlock` unlocks the compositor (unless `enable_unlock_command` is `False`, as in the configuration written by the installer) - this is useful in case you have trouble setting up the lock screen.

### Logging straight into newm (greetd) 

Make sure to install newm-next as well as pywm-next and a newm panel in a way in which the `greeter` user has access.

Place newm-next configuration in `/etc/newm/config.py` and check, after logging in as `greeter`, that `start-newm` works and shows the login panel (login itself should not work). If it works, set

```toml
command = "start-newm"
```

in `/etc/greetd/config.toml`.


## Credits

Thank you to:

- Jonas Bucher for starting newm
- Diego Aguilar for maintaing the atha AUR package and all the support and help you gave newm
- Audrick Yeu for the amazing insight on the project, countless amount of time spent on improving the experience of users, and for the lovely readme video!
- and all the other contributors to both newm, newm-atha and newm-next!
