// qml/ScoreArea.qml
import QtQuick 2.15
import QtQuick.Controls 2.15 as QQC
import QtQuick.Layouts 1.15
import RinUI

QQC.Pane {
    id: root

    padding: 0

    // 本地难度评级（由 appBridge.difficultyComputed 信号填充）
    property string difficultyLabel: ""
    property real difficultyScore: 0
    // 个人成绩预测（由 appBridge.predictionReady 信号填充）
    property string predictionText: ""

    Connections {
        target: appBridge
        function onDifficultyComputed(score, rank, label, charCount, isValid) {
            root.difficultyLabel = isValid ? label : ""
            root.difficultyScore = isValid ? score : 0
        }

        function onPredictionReady(seconds, speed, charCount, confidence, display, isValid) {
            root.predictionText = isValid ? display : ""
        }
    }

    background: Rectangle {
        color: Theme.currentTheme ? Theme.currentTheme.colors.cardColor : Utils.fallbackSurfaceColor
        // 仅上下边线，作为区块分隔
        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            height: 1
            color: Theme.currentTheme ? Theme.currentTheme.colors.dividerBorderColor : Utils.fallbackSecondaryTextColor
        }
        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            height: 1
            color: Theme.currentTheme ? Theme.currentTheme.colors.dividerBorderColor : Utils.fallbackSecondaryTextColor
        }
    }

    RowLayout {
        id: rowLayout
        anchors.fill: parent
        anchors.leftMargin: 20

        PillButton {
            id: typeSpeed
            text: qsTr("速度: %1").arg(appBridge ? appBridge.typeSpeed.toFixed(2) : "0.00")
            checked: true
            Layout.alignment: Qt.AlignVCenter
        }
        PillButton {
            id: keyStroke
            text: qsTr("击键: %1").arg(appBridge ? appBridge.keyStroke.toFixed(2) : "0.00")
            checked: true
            Layout.alignment: Qt.AlignVCenter
        }
        PillButton {
            id: codeLength
            text: qsTr("码长: %1").arg(appBridge ? appBridge.codeLength.toFixed(2) : "0.00")
            checked: true
            Layout.alignment: Qt.AlignVCenter
        }
        PillButton {
            id: keyAccuracy
            text: qsTr("键准: %1").arg(appBridge ? appBridge.keyAccuracy.toFixed(1) : "0.0")
            checked: true
            Layout.alignment: Qt.AlignVCenter
        }
        PillButton {
            id: charNum
            text: qsTr("字数: %1").arg(appBridge ? appBridge.charNum : 0)
            checked: true
            Layout.alignment: Qt.AlignVCenter
        }
        PillButton {
            id: totalTime
            text: qsTr("用时: %1").arg(appBridge ? appBridge.totalTime.toFixed(1) : "0.0")
            checked: true
            Layout.alignment: Qt.AlignVCenter
        }

        Item {
            Layout.fillWidth: true
        }

        // 个人成绩预测：有历史画像时才显示
        PillButton {
            id: predictionBadge
            visible: root.predictionText.length > 0
            text: root.predictionText
            checked: true
            Layout.alignment: Qt.AlignVCenter

            ToolTip {
                text: qsTr("按你的历史打字画像预估用时与速度；把握度=样本充足的字占比")
                parent: parent
                visible: parent.hovered
            }
        }

        // 本地难度评级：文本加载后由后端异步计算，无效文本不显示
        PillButton {
            id: difficultyBadge
            visible: root.difficultyLabel.length > 0
            text: qsTr("难度: %1 %2").arg(root.difficultyLabel).arg(root.difficultyScore.toFixed(2))
            checked: true
            Layout.alignment: Qt.AlignVCenter

            ToolTip {
                text: qsTr("本地难度评分：综合用字生僻度与词组常用度计算，分值越大越难")
                parent: parent
                visible: parent.hovered
            }
        }
    }
}
