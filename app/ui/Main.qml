import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: window
    visible: true
    width: 1060
    height: 740
    minimumWidth: 800
    minimumHeight: 600
    title: "Spotify Playlist Exporter"
    color: "#0b1117"

    readonly property color surface: "#151e27"
    readonly property color borderColor: "#273440"
    readonly property color muted: "#96a6b3"
    readonly property color accent: "#1ed760"
    property int page: 0

    onClosing: function(close) {
        if (!backend.mayClose()) {
            close.accepted = false
            notice.title = "Operação em andamento"
            notice.message = "Aguarde a operação terminar antes de fechar a janela."
            notice.open()
        }
    }

    Connections {
        target: backend
        function onAlert(title, message) {
            notice.title = title
            notice.message = message
            notice.open()
        }
    }

    Dialog {
        id: credentialsDialog
        title: "Credenciais do Spotify"
        modal: true
        anchors.centerIn: parent
        width: Math.min(window.width - 80, 520)
        standardButtons: Dialog.NoButton
        closePolicy: Popup.CloseOnEscape

        onClosed: {
            clientIdField.text = ""
            clientSecretField.text = ""
        }

        background: Rectangle { color: "#202c36"; radius: 14; border.color: window.borderColor }
        header: Label {
            text: "Conectar ao Spotify"
            color: "#f2f6f8"
            font.pixelSize: 20
            font.bold: true
            padding: 22
            bottomPadding: 4
        }
        contentItem: ColumnLayout {
            spacing: 10
            Label {
                text: "Digite suas credenciais. Elas ficam somente na memória e não são salvas."
                color: window.muted
                wrapMode: Text.Wrap
                Layout.fillWidth: true
            }
            Item { Layout.preferredHeight: 4 }
            Label { text: "CLIENT ID"; color: "#91a6b2"; font.pixelSize: 10; font.bold: true; font.letterSpacing: 1.3 }
            TextField {
                id: clientIdField
                Layout.fillWidth: true
                placeholderText: "Client ID"
                color: "#ecf4f6"
                placeholderTextColor: "#71828e"
                selectByMouse: true
                background: Rectangle { radius: 9; color: "#0d151c"; border.color: window.borderColor }
            }
            Label { text: "CLIENT SECRET"; color: "#91a6b2"; font.pixelSize: 10; font.bold: true; font.letterSpacing: 1.3 }
            TextField {
                id: clientSecretField
                Layout.fillWidth: true
                placeholderText: "Client Secret"
                echoMode: TextInput.Password
                passwordCharacter: "●"
                color: "#ecf4f6"
                placeholderTextColor: "#71828e"
                selectByMouse: true
                background: Rectangle { radius: 9; color: "#0d151c"; border.color: window.borderColor }
                onAccepted: connectCredentialsButton.clicked()
            }
            Item { Layout.preferredHeight: 4 }
            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                Button {
                    text: "Cancelar"
                    onClicked: credentialsDialog.close()
                    background: Rectangle { radius: 9; color: "#34414b" }
                    contentItem: Text { text: parent.text; color: "#e2e9ed"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                }
                Button {
                    id: connectCredentialsButton
                    text: "Conectar"
                    enabled: clientIdField.text.trim().length > 0 && clientSecretField.text.trim().length > 0
                    onClicked: {
                        backend.connectSpotify(clientIdField.text, clientSecretField.text)
                        credentialsDialog.close()
                    }
                    background: Rectangle { radius: 9; color: connectCredentialsButton.enabled ? window.accent : "#315441" }
                    contentItem: Text { text: connectCredentialsButton.text; color: "#082716"; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                }
            }
        }
    }

    Dialog {
        id: notice
        property string message: ""
        modal: true
        anchors.centerIn: parent
        width: Math.min(window.width - 80, 500)
        standardButtons: Dialog.Ok
        background: Rectangle { color: "#202c36"; radius: 14; border.color: window.borderColor }
        header: Label {
            text: notice.title
            color: "#f2f6f8"
            font.pixelSize: 20
            font.bold: true
            padding: 22
            bottomPadding: 0
        }
        contentItem: Label {
            text: notice.message
            color: "#d7e2e8"
            wrapMode: Text.Wrap
            padding: 22
            font.pixelSize: 14
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: 242
            color: "#101820"
            border.color: "#1d2933"

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 26
                spacing: 0

                RowLayout {
                    spacing: 12
                    Rectangle {
                        width: 34; height: 34; radius: 10
                        color: window.accent
                        Text { anchors.centerIn: parent; text: "♫"; color: "#08311b"; font.pixelSize: 23; font.bold: true }
                    }
                    Label { text: "PLAYLIST\nEXPORTER"; color: "#f4f8f9"; font.pixelSize: 14; font.bold: true; lineHeight: 0.9 }
                }

                Item { Layout.preferredHeight: 58 }
                Label { text: "WORKSPACE"; color: "#708290"; font.pixelSize: 10; font.bold: true; font.letterSpacing: 2 }
                Item { Layout.preferredHeight: 18 }

                Rectangle {
                    Layout.fillWidth: true
                    height: 46
                    radius: 9
                    color: window.page === 0 ? "#18342b" : "transparent"
                    Row {
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.left: parent.left
                        anchors.leftMargin: 15
                        spacing: 12
                        Text { text: "▤"; color: window.page === 0 ? window.accent : window.muted; font.pixelSize: 19 }
                        Text { text: "Exportar playlist"; color: window.page === 0 ? "#f1fbf5" : window.muted; font.pixelSize: 13; font.bold: true }
                    }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: window.page = 0 }
                }

                Item { Layout.preferredHeight: 8 }

                Rectangle {
                    Layout.fillWidth: true
                    height: 46
                    radius: 9
                    color: window.page === 1 ? "#18342b" : "transparent"
                    Row {
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.left: parent.left
                        anchors.leftMargin: 15
                        spacing: 12
                        Text { text: "☑"; color: window.page === 1 ? window.accent : window.muted; font.pixelSize: 19 }
                        Text { text: "Escolher músicas"; color: window.page === 1 ? "#f1fbf5" : window.muted; font.pixelSize: 13; font.bold: true }
                    }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: window.page = 1 }
                }

                Item { Layout.fillHeight: true }
                Rectangle { Layout.fillWidth: true; height: 1; color: window.borderColor }
                Item { Layout.preferredHeight: 19 }
                RowLayout {
                    spacing: 10
                    Rectangle { width: 9; height: 9; radius: 5; color: backend.connected ? window.accent : "#e88773" }
                    Label { text: backend.connected ? "Spotify conectado" : "Spotify desconectado"; color: window.muted; font.pixelSize: 12 }
                }
                Item { Layout.preferredHeight: 6 }
                Label { text: backend.connected ? backend.displayName : "Aguardando autenticação"; color: "#eef6f8"; font.pixelSize: 13; elide: Text.ElideRight; Layout.fillWidth: true }
            }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: window.page

            ScrollView {
                clip: true

            ColumnLayout {
                width: Math.max(0, window.width - 242)
                spacing: 0

                Item { Layout.preferredHeight: 38 }
                RowLayout {
                    Layout.fillWidth: true
                    Layout.leftMargin: 42
                    Layout.rightMargin: 42
                    Label { text: "VISÃO GERAL"; color: window.accent; font.pixelSize: 11; font.bold: true; font.letterSpacing: 2 }
                    Item { Layout.fillWidth: true }
                    Rectangle {
                        width: 103; height: 29; radius: 15
                        color: backend.connected ? "#173a29" : "#3a2927"
                        Label { anchors.centerIn: parent; text: backend.connected ? "● Conectado" : "● Offline"; color: backend.connected ? "#65e996" : "#f0a597"; font.pixelSize: 11; font.bold: true }
                    }
                }
                Item { Layout.preferredHeight: 17 }
                Label {
                    Layout.leftMargin: 42
                    text: "Sua música, organizada."
                    color: "#f5f8fa"
                    font.pixelSize: 30
                    font.bold: true
                }
                Item { Layout.preferredHeight: 7 }
                Label {
                    Layout.leftMargin: 42
                    text: "Escolha uma playlist e gere uma planilha pronta para usar."
                    color: window.muted
                    font.pixelSize: 14
                }
                Item { Layout.preferredHeight: 27 }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.leftMargin: 42
                    Layout.rightMargin: 42
                    Layout.preferredHeight: 112
                    radius: 16
                    color: window.surface
                    border.color: window.borderColor
                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 24
                        spacing: 20
                        Rectangle {
                            width: 54; height: 54; radius: 15
                            color: "#1d3c2f"
                            Text { anchors.centerIn: parent; text: "♫"; color: window.accent; font.pixelSize: 29 }
                        }
                        ColumnLayout {
                            spacing: 5
                            Label { text: backend.connected ? "Conta conectada" : "Conecte sua conta"; color: "#f0f5f7"; font.pixelSize: 17; font.bold: true }
                            Label { text: backend.connected ? "Pronto para carregar e exportar suas playlists." : "A autorização acontece no navegador com OAuth."; color: window.muted; font.pixelSize: 12 }
                        }
                        Item { Layout.fillWidth: true }
                        Button {
                            id: connectButton
                            text: backend.connected ? "Reconectar" : "Conectar ao Spotify"
                            enabled: !backend.busy
                            onClicked: credentialsDialog.open()
                            implicitWidth: 165
                            implicitHeight: 42
                            background: Rectangle { radius: 10; color: connectButton.enabled ? window.accent : "#3d6050" }
                            contentItem: Text { text: connectButton.text; color: "#082716"; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
                Item { Layout.preferredHeight: 22 }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.leftMargin: 42
                    Layout.rightMargin: 42
                    Layout.preferredHeight: 128
                    radius: 16
                    color: window.surface
                    border.color: window.borderColor
                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 23
                        spacing: 18
                        ColumnLayout {
                            spacing: 6
                            Label { text: "Encontrar no SoundCloud"; color: "#edf5f7"; font.pixelSize: 17; font.bold: true }
                            Label { text: "Crie buscas para as músicas do seu Excel."; color: window.muted; font.pixelSize: 12 }
                            Label { text: "Baixe no site apenas quando o artista permitir."; color: window.muted; font.pixelSize: 11 }
                        }
                        Item { Layout.fillWidth: true }
                        Button {
                            id: soundCloudButton
                            text: "Escolher Excel"
                            enabled: backend.canPrepareSearches
                            onClicked: backend.prepareSoundCloudSearches()
                            implicitWidth: 140
                            implicitHeight: 42
                            background: Rectangle { radius: 9; color: soundCloudButton.enabled ? "#e47f36" : "#664734" }
                            contentItem: Text { text: soundCloudButton.text; color: "#17100c"; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
                Item { Layout.preferredHeight: 22 }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.leftMargin: 42
                    Layout.rightMargin: 42
                    Layout.preferredHeight: 226
                    radius: 16
                    color: window.surface
                    border.color: window.borderColor
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 24
                        spacing: 0
                        Label { text: "Exportar playlist"; color: "#f1f6f8"; font.pixelSize: 18; font.bold: true }
                        Item { Layout.preferredHeight: 6 }
                        Label { text: "Todas as faixas, mesmo em playlists grandes."; color: window.muted; font.pixelSize: 12 }
                        Item { Layout.preferredHeight: 23 }
                        Label { text: "PLAYLIST"; color: "#91a6b2"; font.pixelSize: 10; font.bold: true; font.letterSpacing: 1.5 }
                        Item { Layout.preferredHeight: 9 }
                        ComboBox {
                            id: playlistBox
                            Layout.fillWidth: true
                            Layout.preferredHeight: 44
                            enabled: !backend.busy && backend.playlists.length > 0
                            model: backend.playlists
                            textRole: "name"
                            currentIndex: backend.selectedIndex
                            onActivated: function(index) { backend.selectPlaylist(index) }
                            background: Rectangle { radius: 9; color: "#0d151c"; border.color: window.borderColor }
                            contentItem: Text { text: playlistBox.displayText || "Selecione uma playlist"; color: playlistBox.enabled ? "#ecf4f6" : window.muted; font.pixelSize: 13; verticalAlignment: Text.AlignVCenter; leftPadding: 13; rightPadding: 32; elide: Text.ElideRight }
                            indicator: Text { text: "⌄"; color: window.muted; font.pixelSize: 21; anchors.right: parent.right; anchors.rightMargin: 15; anchors.verticalCenter: parent.verticalCenter }
                        }
                        Item { Layout.preferredHeight: 12 }
                        Label { text: backend.countText; color: window.accent; font.pixelSize: 12; font.bold: true }
                        Item { Layout.fillHeight: true }
                        Button {
                            id: exportButton
                            Layout.fillWidth: true
                            Layout.preferredHeight: 44
                            text: backend.busy ? "Processando..." : "Exportar para Excel   ↗"
                            enabled: backend.canExport
                            onClicked: backend.exportSelected()
                            background: Rectangle { radius: 9; color: exportButton.enabled ? window.accent : "#315441" }
                            contentItem: Text { text: exportButton.text; color: exportButton.enabled ? "#082716" : "#89a597"; font.pixelSize: 13; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
                Item { Layout.preferredHeight: 22 }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.leftMargin: 42
                    Layout.rightMargin: 42
                    Layout.preferredHeight: 108
                    radius: 16
                    color: window.surface
                    border.color: window.borderColor
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 22
                        spacing: 10
                        RowLayout {
                            Label { text: "Progresso"; color: "#edf5f7"; font.pixelSize: 14; font.bold: true }
                            Item { Layout.fillWidth: true }
                            Label { text: backend.progress + "%"; color: window.accent; font.pixelSize: 14; font.bold: true }
                        }
                        ProgressBar {
                            id: progressBar
                            Layout.fillWidth: true
                            Layout.preferredHeight: 8
                            from: 0; to: 100; value: backend.progress
                            background: Rectangle { color: "#2a3943"; radius: 4 }
                            contentItem: Item {
                                Rectangle { width: progressBar.visualPosition * parent.width; height: parent.height; radius: 4; color: window.accent }
                            }
                        }
                        Label { text: backend.activity; color: window.muted; font.pixelSize: 11; elide: Text.ElideRight; Layout.fillWidth: true }
                    }
                }
                Item { Layout.preferredHeight: 22 }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.leftMargin: 42
                    Layout.rightMargin: 42
                    Layout.preferredHeight: 165
                    radius: 16
                    color: window.surface
                    border.color: window.borderColor
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 20
                        spacing: 12
                        Label { text: "Atividade recente"; color: "#edf5f7"; font.pixelSize: 14; font.bold: true }
                        ScrollView {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            TextArea {
                                text: backend.logText
                                readOnly: true
                                color: "#aebdc7"
                                font.family: "Consolas"
                                font.pixelSize: 11
                                wrapMode: TextEdit.Wrap
                                background: Rectangle { color: "#0d151c"; radius: 8 }
                            }
                        }
                    }
                }
                Item { Layout.preferredHeight: 30 }
            }
            }

            Item {
                ColumnLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 42
                    anchors.rightMargin: 42
                    anchors.topMargin: 38
                    anchors.bottomMargin: 30
                    spacing: 0

                    Label { text: "ESCOLHER MÚSICAS"; color: window.accent; font.pixelSize: 11; font.bold: true; font.letterSpacing: 2 }
                    Item { Layout.preferredHeight: 14 }
                    Label { text: "Selecione as faixas."; color: "#f5f8fa"; font.pixelSize: 30; font.bold: true }
                    Item { Layout.preferredHeight: 7 }
                    Label { text: "Carregue o Excel exportado, pesquise e marque o que interessa."; color: window.muted; font.pixelSize: 14 }
                    Item { Layout.preferredHeight: 22 }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 92
                        radius: 16
                        color: window.surface
                        border.color: window.borderColor
                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 20
                            spacing: 18
                            ColumnLayout {
                                spacing: 5
                                Label { text: "Planilha carregada"; color: "#edf5f7"; font.pixelSize: 15; font.bold: true }
                                Label { text: backend.sourceName; color: window.muted; font.pixelSize: 12; elide: Text.ElideMiddle; Layout.maximumWidth: 420 }
                            }
                            Item { Layout.fillWidth: true }
                            Button {
                                id: loadButton
                                text: "Escolher Excel"
                                enabled: !backend.busy
                                onClicked: backend.loadTracksExcel()
                                implicitWidth: 150
                                implicitHeight: 42
                                background: Rectangle { radius: 9; color: loadButton.enabled ? window.accent : "#315441" }
                                contentItem: Text { text: loadButton.text; color: loadButton.enabled ? "#082716" : "#89a597"; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                            }
                        }
                    }
                    Item { Layout.preferredHeight: 16 }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 44
                            radius: 9
                            color: "#0d151c"
                            border.color: searchField.activeFocus ? window.accent : window.borderColor
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 14
                                anchors.rightMargin: 12
                                spacing: 10
                                Text { text: "⌕"; color: window.muted; font.pixelSize: 19 }
                                TextField {
                                    id: searchField
                                    Layout.fillWidth: true
                                    enabled: backend.hasTracks && !backend.busy
                                    placeholderText: "Pesquisar por música, artista ou álbum..."
                                    placeholderTextColor: "#6d7f8c"
                                    color: "#ecf4f6"
                                    font.pixelSize: 13
                                    background: Item {}
                                    text: backend.searchText
                                    onTextEdited: backend.setSearch(text)
                                }
                                Text {
                                    text: "✕"
                                    color: window.muted
                                    font.pixelSize: 14
                                    visible: searchField.text.length > 0
                                    MouseArea {
                                        anchors.fill: parent
                                        anchors.margins: -6
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: { searchField.text = ""; backend.setSearch("") }
                                    }
                                }
                            }
                        }

                        Button {
                            id: chooseVisibleButton
                            text: "Marcar lista"
                            enabled: backend.hasTracks && !backend.busy
                            onClicked: backend.chooseVisible()
                            implicitWidth: 120
                            implicitHeight: 44
                            background: Rectangle { radius: 9; color: "#1b2833"; border.color: window.borderColor }
                            contentItem: Text { text: chooseVisibleButton.text; color: chooseVisibleButton.enabled ? "#dceaf0" : "#5f7280"; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                        Button {
                            id: clearButton
                            text: "Limpar"
                            enabled: backend.chosenCount > 0 && !backend.busy
                            onClicked: backend.clearChoices()
                            implicitWidth: 96
                            implicitHeight: 44
                            background: Rectangle { radius: 9; color: "#1b2833"; border.color: window.borderColor }
                            contentItem: Text { text: clearButton.text; color: clearButton.enabled ? "#dceaf0" : "#5f7280"; font.pixelSize: 12; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                    Item { Layout.preferredHeight: 12 }
                    Label { text: backend.pickerSummary; color: window.accent; font.pixelSize: 12; font.bold: true }
                    Item { Layout.preferredHeight: 12 }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumHeight: 200
                        radius: 16
                        color: window.surface
                        border.color: window.borderColor

                        Label {
                            anchors.centerIn: parent
                            width: parent.width - 60
                            visible: !backend.hasTracks
                            text: "Nenhuma música carregada ainda.\nClique em \"Escolher Excel\" e selecione a planilha exportada pelo aplicativo."
                            color: window.muted
                            font.pixelSize: 13
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.Wrap
                        }

                        ListView {
                            id: trackList
                            anchors.fill: parent
                            anchors.margins: 10
                            visible: backend.hasTracks
                            clip: true
                            spacing: 4
                            model: backend.tracks
                            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                            delegate: Rectangle {
                                id: trackRow
                                required property var modelData
                                readonly property var track: trackRow.modelData

                                width: trackList.width - 12
                                height: 56
                                radius: 9
                                color: trackRow.track.chosen ? "#15302a" : (rowHover.hovered ? "#1a2531" : "transparent")
                                border.color: trackRow.track.chosen ? "#2b6b4d" : "transparent"

                                HoverHandler { id: rowHover }

                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 12
                                    anchors.rightMargin: 12
                                    spacing: 12

                                    Rectangle {
                                        Layout.preferredWidth: 20
                                        Layout.preferredHeight: 20
                                        radius: 5
                                        color: trackRow.track.chosen ? window.accent : "#0d151c"
                                        border.color: trackRow.track.chosen ? window.accent : window.borderColor
                                        Text { anchors.centerIn: parent; text: "✓"; color: "#082716"; font.pixelSize: 13; font.bold: true; visible: trackRow.track.chosen }
                                        MouseArea {
                                            anchors.fill: parent
                                            anchors.margins: -8
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: backend.toggleTrack(trackRow.track.key)
                                        }
                                    }

                                    Label {
                                        text: trackRow.track.number
                                        color: "#5f7280"
                                        font.pixelSize: 11
                                        Layout.preferredWidth: 30
                                    }

                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 2
                                        Label { text: trackRow.track.name; color: "#eef5f7"; font.pixelSize: 13; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true }
                                        Label { text: trackRow.track.artist + (trackRow.track.album ? " · " + trackRow.track.album : ""); color: window.muted; font.pixelSize: 11; elide: Text.ElideRight; Layout.fillWidth: true }
                                    }

                                    Label { text: trackRow.track.duration; color: window.muted; font.pixelSize: 11 }

                                    Repeater {
                                        model: [
                                            { label: "Spotify", kind: "spotify", tint: "#1ed760" },
                                            { label: "SoundCloud", kind: "soundcloud", tint: "#e47f36" },
                                            { label: "Bandcamp", kind: "bandcamp", tint: "#4fb8c9" },
                                            { label: "YT Music", kind: "youtube_music", tint: "#e56a6a" }
                                        ]
                                        delegate: Rectangle {
                                            id: linkChip
                                            required property var modelData
                                            visible: linkChip.modelData.kind !== "spotify" || trackRow.track.hasSpotify
                                            width: linkText.implicitWidth + 20
                                            height: 26
                                            radius: 13
                                            color: linkHover.hovered ? "#22303c" : "#1b2833"
                                            border.color: window.borderColor
                                            HoverHandler { id: linkHover }
                                            Text {
                                                id: linkText
                                                anchors.centerIn: parent
                                                text: linkChip.modelData.label
                                                color: linkChip.modelData.tint
                                                font.pixelSize: 10
                                                font.bold: true
                                            }
                                            MouseArea {
                                                anchors.fill: parent
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: backend.openTrackLink(trackRow.track.key, linkChip.modelData.kind)
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    Item { Layout.preferredHeight: 16 }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10

                        Button {
                            id: exportSelectionButton
                            Layout.fillWidth: true
                            Layout.preferredHeight: 46
                            text: backend.busy ? "Processando..." : "Exportar seleção com links   ↗"
                            enabled: backend.canExportSelection
                            onClicked: backend.exportSelection()
                            background: Rectangle { radius: 9; color: "#1b2833"; border.color: window.borderColor }
                            contentItem: Text { text: exportSelectionButton.text; color: exportSelectionButton.enabled ? "#dceaf0" : "#5f7280"; font.pixelSize: 13; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }

                        Button {
                            id: downloadMp3Button
                            Layout.fillWidth: true
                            Layout.preferredHeight: 46
                            text: backend.busy ? "Processando..." : "Baixar selecionadas em MP3   ↓"
                            enabled: backend.canExportSelection
                            onClicked: backend.downloadSelectionMp3()
                            background: Rectangle { radius: 9; color: downloadMp3Button.enabled ? window.accent : "#315441" }
                            contentItem: Text { text: downloadMp3Button.text; color: downloadMp3Button.enabled ? "#082716" : "#89a597"; font.pixelSize: 13; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        }
                    }
                }
            }
        }
    }
}
