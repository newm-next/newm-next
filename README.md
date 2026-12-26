# newm-next

A Wayland compositor which arranges your windows on an endless wall instead of on numbered workspaces.
You move around on it, zoom out to see more, and zoom in to focus. It is made for laptops and touchpads, and works just as well with the keyboard.

![Overview of the wall with three blocks of windows](./doc/images/blocks.jpg)

- **One wall for everything**: Windows are placed on a grid next to each other, without overlapping. Zoom out and they are resized to stay usable.
- **[Blocks](./doc/blocks.md)**: Put windows into a group and move it around as a whole, with the same keys.
- **Smooth**: Touchpad gestures follow your fingers, and a camera flies over the wall when you go far.
- **[Your look](./doc/look_and_feel.md)**: Shadows, gradient borders which turn or [light up next to the cursor](./doc/look_and_feel.md#living-borders), rounded corners, blur, and animations from plain to jelly.
- **Optional [desktop shell](./shell/README.md)**: Bar, launcher, notifications, quick settings and lock screen.
- **Configured in Python**: Values, or functions if you want something clever. Changes apply without a restart.

newm-next continues [newm](https://github.com/jbuchermn/newm) by Jonas Bucher. Questions, ideas, or just want to show your wall? Join us on [Discord](https://discord.gg/GnCsYRWtBq).

**Contents**: [Requirements](#requirements) · [Install](#install) · [First steps](#first-steps) · [Configuration](#configuration) · [Update and uninstall](#update-and-uninstall) · [Troubleshooting](#troubleshooting) · [Documentation](#documentation)

## Requirements

- **Arch Linux** or a derivative (EndeavourOS, Manjaro, CachyOS, ...). It is developed and tested on Arch itself. For anything else see [other distributions](#other-distributions).
- An up to date system: `sudo pacman -Syu`
- A graphics driver supporting OpenGL ES 2, as Mesa does for Intel and AMD
- `git`, `sudo` (or `doas`), and an internet connection

The installer takes care of everything else. For the desktop shell, some parts depend on services you probably have already: PipeWire with WirePlumber (sound),
NetworkManager (Wi-Fi), BlueZ (Bluetooth) and UPower (battery). Whatever is missing is just not shown.

## Install

On **Fedora** there are [packages](#fedora). On **Arch Linux** and its derivatives use the installer:

```sh
git clone https://github.com/newm-next/newm-next.git
cd newm-next
./install.sh
```

Run it as your user, not as root. It asks for:

1. your **terminal**: foot, alacritty, kitty, wezterm, ghostty, or another one
2. your **keyboard**: QWERTY, AZERTY, or any other layout
3. whether you want the **desktop shell**. Without it there are simple bars, a launcher and a lock screen in the terminal

Then it installs the missing packages, builds newm (a minute or two), writes a configuration, and adds newm to the login screen.
**Log out and choose "newm"**, or run `start-newm` from a TTY.

> Keep the `newm-next` directory, `newm-update` needs it.

### Fedora

```sh
sudo dnf copr enable l0wigh/newm
sudo dnf install newm-next
```

Log out and choose "newm-next". The first start writes a configuration, with the keyboard layout of your system, foot as terminal, and the desktop shell.
Run `newm-setup` to choose something else. newm is updated together with your system. To do without the desktop shell, remove `newm-next-shell` and
run `newm-setup` again.

### What goes where

This is about the installer, packages put newm into `/usr`.


| Path                                            |                                                                      |
|-------------------------------------------------|----------------------------------------------------------------------|
| `~/.config/newm/`                               | Your configuration. Updates never touch it                           |
| `~/.local/share/newm/`                          | newm itself, with its Python packages apart from those of the system |
| `~/.local/bin/`                                 | `start-newm`, `newm-cmd` and `newm-update`                           |
| `/usr/share/wayland-sessions/newm-user.desktop` | The entry on the login screen                                        |
| `~/.cache/newm/`                                | Logs                                                                 |

If there already is a configuration, you are asked whether to keep it. If not, it is renamed, not deleted.

### Without questions

```sh
./install.sh --yes --terminal kitty --keyboard azerty --no-shell
```

`./install.sh --help` lists all options.

### Other distributions

There is no package list for them yet. Install the equivalents of the packages in [installer/distros/arch.sh](./installer/distros/arch.sh) yourself, then:

```sh
./install.sh --skip-packages
```

The versions needed are in the [README of pywm-next](https://github.com/newm-next/pywm-next#build-dependenices), the part of newm written in C. If it works, a file for your
distribution next to `arch.sh` is a very welcome contribution. The Nix flake in this repository does not work at the moment.

## First steps

| Keys                         |                                               |
|------------------------------|-----------------------------------------------|
| `Super`                      | Overview of all windows, and back             |
| `Super+Enter`                | Terminal                                      |
| `Super+Space`                | Launcher                                      |
| `Super+arrows` or `hjkl`     | Go to another window                          |
| `Super+Shift+arrows`         | Move the window                               |
| `Super+Ctrl+arrows`          | Resize the window                             |
| `Super+u` / `Super+n`        | Zoom out / in                                 |
| `Super+f`                    | Fullscreen                                    |
| `Super+v`                    | Let the window float                          |
| `Super+q`                    | Close the window                              |
| `Super+g`                    | Put the window into a [block](./doc/blocks.md) |
| `Super+a`                    | Quick settings (desktop shell only)           |
| `Super+p`                    | Lock the screen                               |
| `Super+Shift+c`              | Apply changes of the configuration            |
| `Super+Shift+p`              | Quit                                          |

On the touchpad:

| Fingers           |                                  |
|-------------------|----------------------------------|
| Three             | Move around on the wall          |
| Four, up / down   | Zoom out / in                    |
| Five              | Launcher                         |
| `Super` + one     | Move the window                  |
| `Super` + two     | Resize the window                |

These are the keys of the configuration written by the installer, all of them can be changed.

## Configuration

Everything is in `~/.config/newm/config.py`. Edit it, then press `Super+Shift+c`. For example:

```python
# A HiDPI screen, and another one to the right of it
outputs = [
    {'name': "eDP-1", 'scale': 2., 'pos_x': 0, 'pos_y': 0},
    {'name': "HDMI-A-1", 'pos_x': 1440, 'pos_y': 0},
]

# Softer animations
anim_time = .5
anim_curve = 'jelly'

# Around the focused window
focus = {
    'gradient': {'primary': "#5cc8c0ff", 'secondary': "#a070ffff", 'angle': 45, 'loop': False},  # loop: True to have it turning all the time
    'reactive': False,  # True to have the border light up where the cursor gets close
}
```

[All options](./doc/config.md) are documented, and [Look and feel](./doc/look_and_feel.md) has examples to copy. The desktop shell has a file of its own,
`~/.config/newm/shell.json`, see [its documentation](./shell/README.md).

A running newm is controlled with `newm-cmd`, e.g. `newm-cmd lock anim` or `newm-cmd update-config`. `newm-cmd --help` lists all commands.

## Update and uninstall

With the packages for Fedora use `dnf`. With the installer:

```sh
newm-update
```

Also run it after a system update which brings a new version of Python. It takes effect the next time newm starts.

```sh
./install.sh uninstall
```

This keeps your configuration, the logs, and the system packages.

## Troubleshooting

**newm does not start, or brings you back to the login screen.** The reason is most likely at the end of `~/.cache/newm/newm_log`. Logs of previous runs are next to it.
Run `start-newm -d` from a TTY to get more details.

**`start-newm` or `newm-update` is not found.** `~/.local/bin` is not in your `PATH`. Add it, or use `~/.local/bin/newm-update`.

**The installation fails.** Update your system first, packages which are not found usually are due to an outdated one. The log is in `~/.local/share/newm/install.log`.

**The bar is gone.** Run `pkill -f shell.qml`, newm starts it again.

**The end of touchpad gestures is not recognized well.** Alternatively newm is able to read the touchpad directly, which is smoother but requires your user to be in the group
`input`. See [gesture providers](./doc/config.md#config-gesture-providers) and the [background](./doc/LEGACY.md#troubleshooting-touchpad).

**Touchscreens** are not supported yet.

Something else? Ask on [Discord](https://discord.gg/GnCsYRWtBq) or open an [issue](https://github.com/newm-next/newm-next/issues), please with your log.

## Documentation

- [Blocks: Arrange windows in groups](./doc/blocks.md)
- [Look and feel](./doc/look_and_feel.md)
- [All configuration options](./doc/config.md)
- [Desktop shell](./shell/README.md)
- [Tips and tricks](./doc/tips_and_tricks.md)
- [Environment variables for Wayland](./doc/env_wayland.md)
- [systemd integration](./doc/systemd.md)
- [Installing on Arch Linux using the AUR](./doc/install_Arch_Linux.md) (not tested with the current version, prefer the installer)
- [The previous README](./doc/LEGACY.md), with more about the idea, the history, and logging in using greetd

## License

[MIT](./LICENSE)

## Credits

Thank you to:

- Jonas Bucher for starting newm
- Atharv "atha" Gupte for keeping it alive as newm-atha
- Diego Aguilar for maintaining the atha AUR package and all the support and help you gave newm
- Audrick Yeu for the amazing insight on the project, countless amount of time spent on improving the experience of users, and for the lovely
  [readme video](https://www.youtube.com/watch?v=IkriZGyjoeU)!
- and all the other contributors to newm, newm-atha and newm-next!
