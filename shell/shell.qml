//@ pragma UseQApplication
import QtQuick
import Quickshell
import Quickshell.Services.Notifications

// Bar, launcher, notifications and control panel - the lock screen is a process of its own, see lock.qml
ShellRoot {
    id: root
    property string open: ""
    property var popups: []
    property int unread: 0

    readonly property var activeScreen: {
        const ws = Newm.workspaces.find(w => w.id === Newm.activeWorkspace);
        return Quickshell.screens.find(s => ws?.outputs.includes(s.name)) ?? Quickshell.screens[0] ?? null;
    }
    // Nothing of it must be on top of, or reachable from, the lock screen
    readonly property bool usable: activeScreen !== null && !Newm.locked

    function toggle(what: string): void {
        open = open === what ? "" : what;
        if (open === "panel") { unread = 0; popups = []; Backlight.refresh(); }
    }

    Connections {
        target: Newm
        function onLockedChanged(): void { root.open = ""; }
        function onEvent(name: string, arg: var): void {
            if (Newm.locked) return;
            if (name === "launcher" || name === "panel") root.toggle(name);
            else if (name === "volume") {
                if (arg === "mute") Audio.toggleMute(); else Audio.setVolume(Audio.volume + arg);
                osd.show("volume");
            } else if (name === "brightness") {
                if (Backlight.available) { Backlight.set(Backlight.value + arg); osd.show("brightness"); }
            }
        }
    }

    Variants {
        model: Quickshell.screens
        Bar {
            required property var modelData
            screen: modelData
            unread: root.unread
            panelOpen: root.open === "panel" && root.activeScreen === modelData
            onPanelRequested: root.toggle("panel")
        }
    }

    LazyLoader { active: root.usable && root.open === "launcher"; Launcher { screen: root.activeScreen; onCloseRequested: root.open = "" } }
    LazyLoader {
        active: root.usable && root.open === "panel"
        ControlPanel { screen: root.activeScreen; notifications: [...server.trackedNotifications.values].reverse(); onCloseRequested: root.open = "" }
    }

    NotificationServer {
        id: server
        keepOnReload: true
        actionsSupported: true
        imageSupported: true
        onNotification: n => {
            n.tracked = true;
            n.closed.connect(() => root.popups = root.popups.filter(p => p !== n));
            if (n.lastGeneration || root.open === "panel") return;
            root.unread++;
            root.popups = [n, ...root.popups].slice(0, 4);
            if (n.urgency !== NotificationUrgency.Critical)
                expire.createObject(root, { notification: n, interval: n.expireTimeout > 0 ? n.expireTimeout : Config.notificationTimeout });
        }
    }
    Component {
        id: expire
        Timer {
            property var notification
            running: true
            onTriggered: {
                root.popups = root.popups.filter(p => p !== notification);
                if (notification?.transient) notification.expire();
                destroy();
            }
        }
    }
    LazyLoader { active: root.usable && root.popups.length > 0; Popups { screen: root.activeScreen; popups: root.popups } }

    Timer {
        id: osd
        property string kind: ""
        interval: 1200
        function show(what: string): void { kind = what; restart(); }
        onTriggered: kind = ""
    }
    LazyLoader {
        active: root.usable && osd.kind !== ""
        Osd {
            screen: root.activeScreen
            icon: osd.kind === "volume" ? Audio.icon : "light_mode"
            value: osd.kind === "volume" ? (Audio.muted ? 0 : Audio.volume) : Backlight.value
        }
    }
}
