# Arch Linux and derivatives (EndeavourOS, Manjaro, CachyOS, ...)
#
# Another distribution needs a file like this one, named after ID or ID_LIKE in its /etc/os-release:
#   distro_packages <feature>...   print the packages for: base, shell, or the name of a terminal
#   distro_install <package>...    install the ones which are missing

distro_packages() {
    local feature
    for feature; do
        case $feature in
        base) echo git gcc meson ninja pkgconf hwdata \
            wayland wayland-protocols libinput libxkbcommon pixman libdrm mesa seatd libliftoff libdisplay-info \
            xorg-xwayland xcb-util-wm xcb-util-errors xcb-util-renderutil \
            python python-pip python-setuptools python-cairo python-numpy python-imageio python-pycparser python-evdev \
            python-gobject python-psutil python-pam python-dasbus brightnessctl ttf-dejavu ;;
        shell) echo quickshell qt6-svg inter-font ttf-material-symbols-variable ;;
        *) echo "$feature" ;;
        esac
    done
}

distro_install() {
    local missing
    missing=$(pacman -T "$@") && return 0
    # shellcheck disable=SC2086
    as_root pacman -S --needed ${YES:+--noconfirm} $missing || {
        warn "If packages were not found, bring your system up to date first: sudo pacman -Syu"
        return 1
    }
}
