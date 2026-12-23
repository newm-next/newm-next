pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// Read from the kernel, written through brightnessctl (which has the permission to do so)
Singleton {
    id: root
    property string device: ""
    property real max: 0
    property real value: 0
    readonly property bool available: max > 0

    signal changedByUser()

    function set(v: real): void {
        value = Math.max(.01, Math.min(1, v));
        Quickshell.execDetached(["brightnessctl", "-q", "-c", "backlight", "set", Math.round(value * 100) + "%"]);
        changedByUser();
    }
    function refresh(): void { if (!query.running) query.running = true; }

    Process {
        id: query
        running: true
        command: ["brightnessctl", "-m", "-c", "backlight"]
        stdout: SplitParser {
            onRead: line => {
                const f = line.split(",");
                if (f.length < 5) return;
                root.device = f[0]; root.max = Number(f[4]); root.value = Number(f[2]) / root.max;
            }
        }
    }
}
