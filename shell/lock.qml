//@ pragma Env QT_WAYLAND_DISABLE_WINDOWDECORATION = 1
import QtQuick
import Quickshell
import Quickshell.Wayland

// Started by newm as its lock panel. newm keeps everything else from getting input while it is locked,
// checks the password itself, and stays locked (and restarts this) should this process ever die
ShellRoot {
    id: root
    property string password: ""
    property bool pending: false
    property bool failed: false
    readonly property var users: Newm.auth?.kind === "auth_request_user" ? Newm.auth.users : []
    property int user: 0

    function submit(): void {
        if (pending || !Newm.auth) return;
        if (users.length > 0) { Newm.reply({ user: users[user] }); return; }
        if (password === "") return;
        pending = true;
        Newm.reply({ cred: password });
        password = "";
    }
    Connections {
        target: Newm
        function onAuthChanged(): void {
            // Asked again after an answer: it was wrong
            root.failed = root.pending && Newm.auth !== null;
            root.pending = false;
            if (Newm.auth === null) root.password = "";
        }
        function onLockedChanged(): void { root.password = ""; root.failed = false; }
    }
    SystemClock { id: clock; precision: SystemClock.Minutes }

    // Other outputs: do not show what is open there
    Variants {
        model: Newm.locked ? Quickshell.screens : []
        PanelWindow {
            required property var modelData
            screen: modelData
            WlrLayershell.namespace: "newm-shell-lock"
            WlrLayershell.layer: WlrLayer.Overlay
            exclusionMode: ExclusionMode.Ignore
            anchors { top: true; bottom: true; left: true; right: true }
            color: "#0d1216"
        }
    }

    FloatingWindow {
        title: "newm lock"
        color: "#0d1216"

        Item {
            anchors.fill: parent
            focus: true
            Keys.onPressed: e => {
                if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) root.submit();
                else if (e.key === Qt.Key_Escape) root.password = "";
                else if (e.key === Qt.Key_Backspace) root.password = e.modifiers & Qt.ControlModifier ? "" : root.password.slice(0, -1);
                else if (root.users.length > 0 && e.key === Qt.Key_Left) root.user = (root.user + root.users.length - 1) % root.users.length;
                else if (root.users.length > 0 && e.key === Qt.Key_Right) root.user = (root.user + 1) % root.users.length;
                else if (e.text !== "" && e.text >= " " && !root.pending) { root.password += e.text; root.failed = false; }
                e.accepted = true;
            }

            Column {
                anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: parent.height * .2 }
                spacing: 4
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: Qt.formatDateTime(clock.date, Config.clock); font { pixelSize: 112; weight: Font.Light }
                }
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: Qt.formatDateTime(clock.date, "dddd d MMMM"); color: Theme.dim; font.pixelSize: 18
                }
            }

            Column {
                anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: parent.height * .2 }
                spacing: 14
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: root.users.length > 0 ? "‹  " + root.users[root.user] + "  ›" : Newm.auth?.user ?? ""
                    font { pixelSize: 16; weight: Font.DemiBold }
                }
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    visible: root.users.length === 0
                    width: 300; height: 48; radius: 24
                    color: Theme.raised
                    border { width: 1; color: root.failed ? Theme.danger : root.password !== "" ? Theme.accent : Theme.line }
                    Row {
                        anchors.centerIn: parent; spacing: 6
                        Repeater {
                            model: Math.min(root.password.length, 20)
                            Rectangle { width: 9; height: 9; radius: 5; color: Theme.text }
                        }
                    }
                    Label {
                        anchors.centerIn: parent; visible: root.password === ""
                        color: root.failed ? Theme.danger : Theme.dim
                        text: root.pending ? qsTr("Checking…") : root.failed ? qsTr("Wrong password") : Newm.auth ? qsTr("Password") : qsTr("Waiting for newm…")
                    }
                }
            }
        }
    }
}
