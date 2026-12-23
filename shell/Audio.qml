pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Services.Pipewire

Singleton {
    readonly property var sink: Pipewire.defaultAudioSink
    readonly property bool available: sink?.audio != null
    readonly property real volume: sink?.audio?.volume ?? 0
    readonly property bool muted: sink?.audio?.muted ?? false
    readonly property string icon: muted || volume < .005 ? "volume_off" : volume < .5 ? "volume_down" : "volume_up"

    function setVolume(v: real): void {
        if (!available) return;
        sink.audio.muted = false;
        sink.audio.volume = Math.max(0, Math.min(1, v));
    }
    function toggleMute(): void { if (available) sink.audio.muted = !sink.audio.muted; }

    PwObjectTracker { objects: [Pipewire.defaultAudioSink] }
}
