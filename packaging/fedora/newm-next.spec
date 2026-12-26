Name:           newm-next
# Taken from setup.py by srpm.sh
Version:        @VERSION@
Release:        1%{?dist}
Summary:        Wayland compositor made for touchpads

License:        MIT
URL:            https://github.com/newm-next/newm-next
Source0:        %{name}-%{version}.tar.gz
Source1:        MaterialSymbolsRounded.ttf
Source2:        LICENSE.icons

BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  pyproject-rpm-macros
BuildRequires:  python3-setuptools
BuildRequires:  python3-pip
BuildRequires:  python3-wheel

# Increase this if newm needs something new of pywm
Requires:       python3-pywm >= 0.3.2
Requires:       python3-gobject-base
Requires:       dejavu-sans-mono-fonts
Recommends:     %{name}-shell = %{version}-%{release}
Recommends:     foot
Recommends:     brightnessctl
Recommends:     wireplumber

%description
newm is a Wayland compositor written with laptops and touchpads in mind:
windows are arranged on a wall to scroll along and to zoom out of.

%package shell
Summary:        Desktop shell for newm
# The icons are Apache-2.0
License:        MIT AND Apache-2.0
Requires:       %{name} = %{version}-%{release}
Requires:       quickshell
Requires:       qt6-qtsvg
Requires:       rsms-inter-fonts

%description shell
Bar, launcher, notifications, quick settings and lock screen for newm. Without
it, newm has simple ones running in a terminal.

%prep
%autosetup
cp %{SOURCE2} .

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files -l newm newm_panel_basic

share=%{buildroot}%{_datadir}/%{name}
mkdir -p $share/installer
cp -r shell $share/shell
rm $share/shell/README.md
cp -r installer/config $share/installer/config
install -Dm755 install.sh $share/install.sh
install -Dm644 newm/resources/wallpaper.jpg $share/wallpaper.jpg
# Has install.sh leave installing to dnf
touch $share/packaged

cat > newm-setup <<'END'
#!/bin/sh
exec %{_datadir}/%{name}/install.sh setup "$@"
END
install -Dm755 newm-setup %{buildroot}%{_bindir}/newm-setup
install -Dm644 newm/resources/newm.desktop %{buildroot}%{_datadir}/wayland-sessions/newm.desktop
install -Dm644 %{SOURCE1} %{buildroot}%{_datadir}/fonts/%{name}/MaterialSymbolsRounded.ttf

%check
# Everything apart from what needs pywm, which is not there when building
%{py3_test_envvars} %{python3} -m compileall -q newm newm_panel_basic
bash -n install.sh

%files -f %{pyproject_files}
%doc README.md doc
%{_bindir}/newm-cmd
%{_bindir}/newm-panel-basic
%{_bindir}/newm-setup
%{_bindir}/start-newm
%{_bindir}/.start-newm
%{_datadir}/wayland-sessions/newm.desktop
%dir %{_datadir}/%{name}
%{_datadir}/%{name}/install.sh
%{_datadir}/%{name}/installer
%{_datadir}/%{name}/packaged
%{_datadir}/%{name}/wallpaper.jpg

%files shell
%license LICENSE LICENSE.icons
%doc shell/README.md
%{_datadir}/%{name}/shell
%{_datadir}/fonts/%{name}

%changelog
