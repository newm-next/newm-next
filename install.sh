#!/usr/bin/env bash
# Installs newm for the current user. See --help, or just run it and answer the questions.
set -euo pipefail

DATA=${XDG_DATA_HOME:-$HOME/.local/share}/newm
CONF=${XDG_CONFIG_HOME:-$HOME/.config}/newm
BIN=$HOME/.local/bin
SESSION=/usr/share/wayland-sessions/newm-user.desktop
OPTIONS=$DATA/options
LOG=$DATA/install.log
MARK="Installed by newm's install.sh"
NEWM_REPO=https://github.com/newm-next/newm-next.git
TERMINALS=(foot alacritty kitty wezterm ghostty)

usage() {
    cat <<EOF
Usage: ./install.sh [install|update|uninstall] [options]

  --terminal NAME        ${TERMINALS[*]}, or any command supporting -e
  --keyboard LAYOUT      qwerty (default), azerty, or an xkb layout like de or us:intl
  --shell | --no-shell   with or without the desktop shell (bar, launcher, notifications, lock screen)
  --config keep|new      what to do with an existing configuration (new: a backup is made)
  --pywm SOURCE          directory or git url to take pywm from
  --skip-packages        do not install system packages
  --no-session           do not add newm to the login screen
  -y, --yes              ask nothing, use defaults for whatever is not given

Everything goes to $DATA, except for the commands in $BIN,
the configuration in $CONF and the entry of the login screen.
EOF
}

usage_setup() {
    cat <<EOF
Usage: newm-setup [options]

Writes a configuration for newm to $CONF. The first start of newm does so as well, asking nothing.

  --terminal NAME        ${TERMINALS[*]}, or any command supporting -e
  --keyboard LAYOUT      system (default), qwerty, azerty, or an xkb layout like de or us:intl
  --shell | --no-shell   with or without the desktop shell (bar, launcher, notifications, lock screen)
  --config keep|new      what to do with an existing configuration (new: a backup is made)
  -y, --yes              ask nothing, use defaults for whatever is not given
EOF
}

if [ -t 1 ]; then B=$'\e[1m' D=$'\e[2m' C=$'\e[36m' R=$'\e[31m' Y=$'\e[33m' N=$'\e[0m'; else B='' D='' C='' R='' Y='' N=''; fi
step() { echo "${C}::${N} ${B}$*${N}"; }
warn() { echo "${Y}!${N} $*" >&2; }
die() { echo "${R}Error:${N} $*" >&2; exit 1; }
as_root() {
    if command -v sudo > /dev/null; then sudo "$@"
    elif command -v doas > /dev/null; then doas "$@"
    else die "Neither sudo nor doas found, cannot run: $*"; fi
}
logged() {
    if ! "$@" >> "$LOG" 2>&1; then
        tail -n 25 "$LOG" >&2
        die "Failed: $* - the full log is in $LOG"
    fi
}

# ask VARIABLE question default choice... - a choice is "value|description"
ask() {
    local var=$1 question=$2 default=$3 i answer choice; shift 3
    echo; echo "${B}$question${N}"
    i=0
    for choice; do
        i=$((i + 1))
        printf '  %s) %-11s %s%s%s\n' "$i" "${choice%%|*}" "$D" "${choice#*|}" "$N"
    done
    while true; do
        read -rp "${C}>${N} [$default] " answer < /dev/tty || die "Cancelled"
        answer=${answer:-$default}
        if [[ $answer =~ ^[0-9]+$ ]] && ((answer >= 1 && answer <= $#)); then answer=${!answer}; answer=${answer%%|*}; fi
        for choice; do [ "$answer" = "${choice%%|*}" ] && { printf -v "$var" %s "$answer"; return; }; done
        echo "Please answer with one of the numbers or names above"
    done
}
ask_text() {
    local answer
    read -rp "$2 " answer < /dev/tty || die "Cancelled"
    [ -n "$answer" ] || die "Nothing given"
    printf -v "$1" %s "$answer"
}

load_distro() {
    local ids id
    ids=$(. /etc/os-release && echo "${ID:-} ${ID_LIKE:-}")
    for id in $ids; do
        [ -f "$SRC/installer/distros/$id.sh" ] || continue
        # shellcheck source=installer/distros/arch.sh
        . "$SRC/installer/distros/$id.sh"
        return
    done
    die "There is no package list for your distribution (${ids:-unknown}) yet, so far there are: $(basename -s .sh -a "$SRC"/installer/distros/*.sh | xargs)
You can install the packages listed in installer/distros/arch.sh yourself and use --skip-packages."
}

# How to run a command in a terminal
terminal_run() {
    case $1 in
    foot | kitty) echo "$1" ;;
    wezterm) echo "wezterm start --always-new-process --" ;;
    ghostty) echo "ghostty --gtk-single-instance=false -e" ;;
    *) echo "$1 -e" ;;
    esac
}

# Without the shell the lock screen runs in a terminal. Not every one is suitable: newm recognizes it by its pid, and it has to
# get the keyboard while locked (ghostty does not) - nobody wants to find out in front of a locked screen
panel_terminal() {
    case $TERMINAL in
    foot | alacritty | kitty | wezterm) echo "$TERMINAL" ;;
    *) echo foot ;;
    esac
}

choose() {
    local t list=()
    if [ -z "$TERMINAL" ]; then
        TERMINAL=foot
        for t in "${TERMINALS[@]}"; do
            list+=("$t|$(command -v "$t" > /dev/null && echo "already installed" || true)")
        done
        list+=("other|give a command")
        if [ -z "$YES" ]; then ask TERMINAL "Which terminal?" foot "${list[@]}"; fi
        if [ "$TERMINAL" = other ]; then ask_text TERMINAL "Command (it has to support -e):"; fi
    fi
    if [ -z "$KEYBOARD" ]; then
        KEYBOARD=qwerty; list=()
        if [ -n "$PACKAGED" ]; then KEYBOARD=system; list=("system|$(system_keyboard)"); fi
        if [ -z "$YES" ]; then ask KEYBOARD "Which keyboard?" "$KEYBOARD" ${list[@]+"${list[@]}"} "qwerty|" "azerty|" "other|give an xkb layout"; fi
        if [ "$KEYBOARD" = other ]; then ask_text KEYBOARD "Layout, optionally with a variant (e.g. de, us:intl):"; fi
    fi
    if [ -z "$SHELL_UI" ]; then
        SHELL_UI=yes
        if [ -n "$PACKAGED" ] && [ ! -d "$SHARE/shell" ]; then SHELL_UI=no
        elif [ -z "$YES" ]; then ask SHELL_UI "Install the desktop shell?" yes "yes|bar, launcher, notifications, quick settings, lock screen" \
            "no|only what comes with newm: simple bars, launcher and lock screen in the terminal"; fi
    fi

    if [ "$KEYBOARD" = system ]; then KEYBOARD=$(system_keyboard); fi
    case $KEYBOARD in
    qwerty) LAYOUT=us VARIANT='' ;;
    azerty) LAYOUT=fr VARIANT='' ;;
    *:*) LAYOUT=${KEYBOARD%%:*} VARIANT=${KEYBOARD#*:} ;;
    *) LAYOUT=$KEYBOARD VARIANT='' ;;
    esac
    [[ $LAYOUT$VARIANT =~ ^[A-Za-z0-9_,()-]+$ ]] || die "Not a keyboard layout: $KEYBOARD"
    [[ $TERMINAL =~ ^[A-Za-z0-9_./-]+$ ]] || die "Not a command: $TERMINAL"
    [[ $SHELL_UI = yes || $SHELL_UI = no ]] || die "Unexpected: $SHELL_UI"

    # Ours and never edited: nothing to lose
    if [ -e "$CONF/config.py" ] && [ "$(checksum)" != "$CONFIG_SUM" ]; then
        if [ -z "$CONFIG" ]; then
            CONFIG=keep
            if [ -z "$YES" ]; then ask CONFIG "There already is a configuration in $CONF" keep "keep|your choices above are not applied to it" "new|the current one is kept as a backup"; fi
        fi
    else
        CONFIG=new
    fi
}

# The keyboard layout chosen when installing the system
system_keyboard() {
    local layout variant file=/etc/X11/xorg.conf.d/00-keyboard.conf
    layout=$(sed -n 's/^XKBLAYOUT="\?\([^"]*\)"\?$/\1/p' /etc/vconsole.conf 2> /dev/null || true)
    variant=$(sed -n 's/^XKBVARIANT="\?\([^"]*\)"\?$/\1/p' /etc/vconsole.conf 2> /dev/null || true)
    if [ -z "$layout" ]; then
        layout=$(sed -n 's/^ *Option *"XkbLayout" *"\(.*\)".*/\1/p' "$file" 2> /dev/null || true)
        variant=$(sed -n 's/^ *Option *"XkbVariant" *"\(.*\)".*/\1/p' "$file" 2> /dev/null || true)
    fi
    echo "${layout:-us}${variant:+:$variant}"
}

checksum() { [ -f "$CONF/config.py" ] && sha256sum < "$CONF/config.py" | cut -d' ' -f1; }

packages() {
    local features=(base)
    if [ "$SHELL_UI" = yes ]; then features+=(shell); fi
    # Any other one is up to the user
    if ! command -v "$TERMINAL" > /dev/null && [[ " ${TERMINALS[*]} " = *" $TERMINAL "* ]]; then features+=("$TERMINAL"); fi
    if [ "$SHELL_UI" = no ]; then features+=("$(panel_terminal)"); fi
    # shellcheck disable=SC2046
    distro_install $(distro_packages "${features[@]}")
}

build() {
    local pywm=$PYWM
    : > "$LOG"
    if [ ! -d "$pywm" ]; then
        if [ -d "$DATA/pywm/.git" ] && [ "$(git -C "$DATA/pywm" remote get-url origin)" = "$pywm" ]; then
            logged git -C "$DATA/pywm" pull --ff-only
        else
            rm -rf "$DATA/pywm"
            logged git clone "$pywm" "$DATA/pywm"
        fi
        logged git -C "$DATA/pywm" submodule update --init --recursive
        pywm=$DATA/pywm
    fi

    # The previous version stays usable if this fails
    rm -rf "$DATA/venv.old"
    if [ -d "$DATA/venv" ]; then
        mv "$DATA/venv" "$DATA/venv.old"
        trap 'rm -rf "$DATA/venv"; mv "$DATA/venv.old" "$DATA/venv"' EXIT
    fi
    logged python3 -m venv --system-site-packages "$DATA/venv"
    # Build from copies, to not leave anything in (or reuse anything of) the sources
    rm -rf "$DATA/build"; mkdir "$DATA/build"
    cp -r "$pywm" "$DATA/build/pywm"; rm -rf "$DATA/build/pywm/build"
    mkdir "$DATA/build/newm"; cp -r "$SRC"/{setup.py,README.md,bin,newm,newm_panel_basic} "$DATA/build/newm"
    logged "$DATA/venv/bin/python" -m pip install --no-build-isolation --disable-pip-version-check "$DATA/build/pywm" "$DATA/build/newm"
    logged "$DATA/venv/bin/python" -c "import newm, pywm._pywm"
    rm -rf "$DATA/build" "$DATA/venv.old"
    trap - EXIT

    # Even if not wanted, a configuration which has been kept might use it
    rm -rf "$DATA/shell"
    cp -r "$SRC/shell" "$DATA/shell"
}

commands() {
    mkdir -p "$BIN"
    cat > "$BIN/start-newm" <<EOF
#!/bin/sh
# $MARK
if ! "$DATA/venv/bin/python" -c "import pywm._pywm" 2> /dev/null; then
    echo "The libraries used by newm have changed (system update?), please run: newm-update" >&2
    sleep 5
    exit 1
fi
exec "$DATA/venv/bin/start-newm" "\$@"
EOF
    printf '#!/bin/sh\n# %s\nexec "%s" "$@"\n' "$MARK" "$DATA/venv/bin/newm-cmd" > "$BIN/newm-cmd"
    printf '#!/bin/sh\n# %s\nexec "%s" update "$@"\n' "$MARK" "$SRC/install.sh" > "$BIN/newm-update"
    chmod +x "$BIN"/{start-newm,newm-cmd,newm-update}
}

session() {
    local file=$DATA/newm.desktop
    printf '# %s\n[Desktop Entry]\nName=newm\nComment=A touchpad and touchscreen focused wayland compositor\nExec=%s\nType=Application\nDesktopNames=newm\n' \
        "$MARK" "$BIN/start-newm" > "$file"
    [ "$(cat "$file")" = "$(cat "$SESSION" 2> /dev/null)" ] || as_root install -Dm644 "$file" "$SESSION"
}

configure() {
    mkdir -p "$CONF"
    local text part=basic run
    run=$(terminal_run "$TERMINAL")
    if [ "$SHELL_UI" = yes ]; then part=shell; fi
    if [ "$CONFIG" = new ] && [ -e "$CONF/config.py" ] && [ "$(checksum)" != "$CONFIG_SUM" ]; then
        local backup; backup=$CONF/config.py.$(date +%Y%m%d-%H%M%S)
        mv "$CONF/config.py" "$backup"
        echo "Your previous configuration is now $backup"
    fi
    text=$(cat "$SRC/installer/config/head.py" "$SRC/installer/config/$part.py")
    text=${text//@DATE@/"$(date +%F)"}
    text=${text//@TERMINAL@/"$TERMINAL"}
    text=${text//@TERMINAL_RUN@/"$run"}
    text=${text//@PANEL_RUN@/"$(terminal_run "$(panel_terminal)")"}
    text=${text//@XKB_LAYOUT@/"$LAYOUT"}
    text=${text//@XKB_VARIANT@/"$VARIANT"}
    text=${text//@SHELL@/"$SHARE/shell"}
    text=${text//@BIN@/"$NEWM_BIN"}
    text=${text//@WALLPAPER@/"$SHARE/wallpaper.jpg"}
    if [ "$CONFIG" = keep ]; then
        printf '%s\n' "$text" > "$CONF/config.example.py"
        echo "Your configuration has not been touched, one with the options chosen now is $CONF/config.example.py"
    else
        printf '%s\n' "$text" > "$CONF/config.py"
        CONFIG_SUM=$(checksum)
    fi
    if [ "$SHELL_UI" = yes ] && [ ! -e "$CONF/shell.json" ]; then
        cat > "$CONF/shell.json" <<EOF
{
    "accent": "#5cc8c0",
    "font": "Inter",
    "clock": "HH:mm",
    "terminal": "$run",
    "notificationTimeout": 6000
}
EOF
    elif [ "$SHELL_UI" = yes ]; then
        sed -i "s#\(\"terminal\": *\)\"[^\"]*\"#\1\"$run\"#" "$CONF/shell.json"
    fi
}

save_options() {
    declare -p TERMINAL KEYBOARD SHELL_UI PYWM CONFIG_SUM SESSION_ENTRY | sed 's/^declare -[^ ]* //' > "$OPTIONS"
}

cmd_install() {
    local update=$1
    if [ -z "$update" ]; then
        echo "${B}newm${N} - installation for $USER_NAME"
        [ -n "$YES" ] || { : < /dev/tty; } 2> /dev/null || die "No terminal to ask questions on, use --yes and the options in --help"
        choose
        echo
        echo "  terminal  $TERMINAL"
        echo "  keyboard  $KEYBOARD"
        echo "  shell     $SHELL_UI"
        echo "  config    $CONFIG"
        echo
        if [ -z "$YES" ]; then
            local go; ask go "Go ahead?" yes "yes|" "no|"
            [ "$go" = yes ] || exit 0
            echo
        fi
    fi

    mkdir -p "$DATA"
    if [ -z "$SKIP_PACKAGES" ]; then step "System packages"; packages; fi
    step "Building (about a minute)"; build
    cp "$SRC/newm/resources/wallpaper.jpg" "$DATA/wallpaper.jpg"
    commands
    if [ -z "$update" ]; then step "Configuration"; configure; fi
    save_options
    if [ "$SESSION_ENTRY" = yes ]; then step "Login screen"; session; fi

    echo
    if [ -n "$update" ]; then step "Updated, takes effect the next time newm starts"; return; fi
    step "Done"
    echo "Log out and choose ${B}newm${N} on the login screen, or run ${B}start-newm${N} from a tty."
    case ":$PATH:" in *":$BIN:"*) ;; *) echo "$BIN is not in your PATH, from a tty use $BIN/start-newm" ;; esac
    echo
    echo "  Super                overview             Super+Enter      terminal"
    echo "  Super+Space          launcher             Super+q          close window"
    echo "  Super+arrows/hjkl    change window        Super+f          fullscreen"
    if [ "$SHELL_UI" = yes ]; then
    echo "  Super+a              quick settings       Super+p          lock"
    else
    echo "  Super+p              lock"
    fi
    echo "  Super+Shift+p        quit"
    echo
    echo "All shortcuts and settings: $CONF/config.py"
    echo "Later: newm-update, or $SRC/install.sh uninstall"
}

# newm comes from a package, all there is to do is to write a configuration
cmd_setup() {
    local missing=()
    echo "${B}newm${N} - configuration for $USER_NAME"
    [ -n "$YES" ] || { : < /dev/tty; } 2> /dev/null || die "No terminal to ask questions on, use --yes and the options in --help"
    choose
    mkdir -p "$DATA"
    configure
    save_options
    if [ "$CONFIG" = new ]; then step "Written to $CONF/config.py, takes effect the next time newm starts"; fi

    command -v "$TERMINAL" > /dev/null || missing+=("$TERMINAL")
    if [ "$SHELL_UI" = no ]; then
        command -v "$(panel_terminal)" > /dev/null || [ "$(panel_terminal)" = "$TERMINAL" ] || missing+=("$(panel_terminal)")
    elif [ ! -d "$SHARE/shell" ]; then
        missing+=(newm-next-shell)
    fi
    [ ${#missing[@]} -eq 0 ] || warn "Still to be installed: ${missing[*]}"
}

cmd_update() {
    [ -f "$OPTIONS" ] || die "newm has not been installed with this installer"
    if [ -z "$RESTARTED" ] && [ -d "$SRC/.git" ] && git -C "$SRC" rev-parse '@{upstream}' > /dev/null 2>&1; then
        step "Sources"
        git -C "$SRC" pull --ff-only || warn "Could not update $SRC, using it as it is"
        # This script might be a new one now
        RESTARTED=1 exec "$SRC/install.sh" "${ARGS[@]}"
    fi
    cmd_install update
}

cmd_uninstall() {
    local f go=yes
    [ -f "$OPTIONS" ] || die "newm has not been installed with this installer"
    if [ -z "$YES" ]; then
        ask go "Remove newm? Your configuration in $CONF and system packages are kept" no "yes|" "no|"
        [ "$go" = yes ] || exit 0
    fi
    for f in "$BIN"/{start-newm,newm-cmd,newm-update}; do
        if grep -qs "$MARK" "$f"; then rm "$f"; fi
    done
    if grep -qs "$MARK" "$SESSION"; then as_root rm "$SESSION"; fi
    # The sources might be in there as well, see the bottom of this file
    rm -rf "$DATA"
    step "newm has been removed"
}

main() {
    ARGS=("$@")
    local usage=usage
    if [ -n "$PACKAGED" ]; then usage=usage_setup; shift; fi
    local action=install given_terminal='' given_keyboard='' given_shell='' given_pywm='' given_session=''
    YES='' CONFIG='' CONFIG_SUM='' SKIP_PACKAGES='' RESTARTED=${RESTARTED:-}
    USER_NAME=$(id -un)
    value() { [ $# -ge 2 ] && [ -n "$2" ] || die "$1 needs a value"; }
    while [ $# -gt 0 ]; do
        case $1 in
        install | update | uninstall)
            [ -z "$PACKAGED" ] || die "newm has been installed by your package manager, use it to $1 newm"
            action=$1 ;;
        --terminal) value "$@"; given_terminal=$2; shift ;;
        --keyboard) value "$@"; given_keyboard=$2; shift ;;
        --shell) given_shell=yes ;;
        --no-shell) given_shell=no ;;
        --config) value "$@"; CONFIG=$2; shift; [[ $CONFIG = keep || $CONFIG = new ]] || die "--config: keep or new" ;;
        --pywm) value "$@"; given_pywm=$2; shift; if [ -d "$given_pywm" ]; then given_pywm=$(realpath "$given_pywm"); fi ;;
        --skip-packages) SKIP_PACKAGES=1 ;;
        --no-session) given_session=no ;;
        -y | --yes) YES=1 ;;
        -h | --help) $usage; exit ;;
        *) $usage >&2; die "Unknown option: $1" ;;
        esac
        shift
    done

    [ "$(id -u)" != 0 ] || die "Please run this as your user, it asks for more rights when needed"
    [[ $DATA$CONF$BIN != *[[:space:]\"\\]* ]] || die "newm does not support paths with spaces: $DATA"

    TERMINAL='' KEYBOARD='' SHELL_UI='' PYWM=https://github.com/newm-next/pywm-next.git SESSION_ENTRY=yes
    if [ -f "$OPTIONS" ]; then
        # shellcheck source=/dev/null
        . "$OPTIONS"
        # Installing again: ask again
        if [ "$action" = install ]; then TERMINAL='' KEYBOARD='' SHELL_UI=''; fi
    fi
    TERMINAL=${given_terminal:-$TERMINAL} KEYBOARD=${given_keyboard:-$KEYBOARD} SHELL_UI=${given_shell:-$SHELL_UI}
    PYWM=${given_pywm:-$PYWM} SESSION_ENTRY=${given_session:-$SESSION_ENTRY}

    if [ -n "$PACKAGED" ]; then cmd_setup; return; fi
    if [ "$action" = uninstall ]; then cmd_uninstall; return; fi
    [ "$action" = install ] || [ -z "$given_terminal$given_keyboard$given_shell$CONFIG" ] || die "To change options, run install again instead of update"
    [ -n "$SKIP_PACKAGES" ] || load_distro
    "cmd_$action" "$([ "$action" = update ] && echo update || true)"
}

SRC=$(cd "$(dirname "${BASH_SOURCE[0]:-.}")" && pwd)
# Where the shell and the commands used by the configuration are
SHARE=$DATA NEWM_BIN=$DATA/venv/bin PACKAGED=''
if [ -f "$SRC/packaged" ]; then
    [ "${1:-}" = setup ] || die "newm has been installed by your package manager, run newm-setup to write a configuration"
    SHARE=$SRC NEWM_BIN=/usr/bin PACKAGED=1 OPTIONS=$DATA/setup-options
elif [ ! -f "$SRC/installer/config/head.py" ] || [ ! -f "$SRC/setup.py" ]; then
    # curl .. | bash
    command -v git > /dev/null || die "Please install git first"
    SRC=$DATA/src
    if [ -d "$SRC/.git" ]; then git -C "$SRC" pull --ff-only; else mkdir -p "$DATA"; git clone "$NEWM_REPO" "$SRC"; fi
    # Whatever is started must not read the rest of this script as its input
    if { : < /dev/tty; } 2> /dev/null; then exec "$SRC/install.sh" "$@" < /dev/tty; fi
    exec "$SRC/install.sh" "$@" < /dev/null
fi
main "$@"
exit
