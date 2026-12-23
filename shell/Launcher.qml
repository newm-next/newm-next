import QtQuick
import Quickshell
import Quickshell.Widgets

Overlay {
    id: root

    function score(app: var, q: string): int {
        const name = app.name.toLowerCase();
        if (name.startsWith(q)) return 4;
        if (name.split(/[\s-]+/).some(w => w.startsWith(q))) return 3;
        if (name.includes(q)) return 2;
        const other = [app.genericName, app.comment, ...app.keywords].join(" ").toLowerCase();
        return other.includes(q) ? 1 : 0;
    }
    readonly property var results: {
        const q = input.text.trim().toLowerCase();
        const apps = [...DesktopEntries.applications.values].filter(a => !a.noDisplay);
        const byName = (a, b) => a.name.localeCompare(b.name);
        if (q === "") return apps.sort(byName);
        return apps.map(a => ({ a: a, s: score(a, q) })).filter(r => r.s > 0)
            .sort((x, y) => y.s - x.s || byName(x.a, y.a)).map(r => r.a);
    }
    function launch(app: var): void {
        if (!app) return;
        closeRequested();
        const cmd = app.runInTerminal ? [...Config.terminal.split(" "), ...app.command] : [...app.command];
        Quickshell.execDetached({ command: cmd, workingDirectory: app.workingDirectory || Quickshell.env("HOME") });
    }

    Rectangle {
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: parent.height * .18 }
        width: Math.min(560, parent.width - 40); height: Math.min(484, parent.height * .7)
        radius: Theme.radius; color: Theme.panel; border { width: 1; color: Theme.line }
        MouseArea { anchors.fill: parent }

        Icon { id: glass; x: 20; y: 16; height: 28; text: "search"; size: 22; color: Theme.dim }
        TextInput {
            id: input
            anchors { left: glass.right; leftMargin: 12; right: parent.right; rightMargin: 20 }
            y: 16; height: 28
            focus: true; clip: true
            color: Theme.text; selectionColor: Theme.accent
            font { family: Theme.font; pixelSize: 17 }
            verticalAlignment: TextInput.AlignVCenter
            onTextChanged: list.currentIndex = 0
            onAccepted: root.launch(root.results[list.currentIndex])
            Keys.onDownPressed: list.incrementCurrentIndex()
            Keys.onUpPressed: list.decrementCurrentIndex()
            Keys.onTabPressed: list.incrementCurrentIndex()
            Label { anchors.fill: parent; visible: input.text === ""; text: qsTr("Search applications"); color: Theme.dim; font.pixelSize: 17 }
        }
        Rectangle { y: 59; width: parent.width; height: 1; color: Theme.line }

        ListView {
            id: list
            anchors { fill: parent; topMargin: 66; leftMargin: 8; rightMargin: 8; bottomMargin: 8 }
            clip: true
            model: root.results
            highlightMoveDuration: 80; highlightResizeDuration: 0
            highlight: Rectangle { radius: 10; color: Theme.hover }
            delegate: Item {
                id: row
                required property var modelData
                required property int index
                width: ListView.view.width; height: 48
                IconImage {
                    x: 12; anchors.verticalCenter: parent.verticalCenter; implicitSize: 28
                    source: Quickshell.iconPath(row.modelData.icon, true)
                    Icon { anchors.centerIn: parent; visible: parent.source == ""; text: "apps"; size: 24; color: Theme.dim }
                }
                Column {
                    anchors { left: parent.left; leftMargin: 54; right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                    Label { width: parent.width; text: row.modelData.name; font.pixelSize: 14 }
                    Label { width: parent.width; visible: text !== ""; text: row.modelData.comment || row.modelData.genericName; color: Theme.dim; font.pixelSize: 11 }
                }
                MouseArea {
                    anchors.fill: parent; hoverEnabled: true
                    onPositionChanged: list.currentIndex = row.index
                    onClicked: root.launch(row.modelData)
                }
            }
            Label { anchors.centerIn: parent; visible: list.count === 0; text: qsTr("No application found"); color: Theme.dim }
        }
    }
}
