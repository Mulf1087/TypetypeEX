import QtQuick 2.15
import QtQuick.Controls 2.15
import "../../themes"
import "../../components"


ItemDelegate {
    id: root
    property var itemData
    property int parentIndex: -1
    property var currentPage

    /* 带 sourceKey 的子项与父项共用同一页面 URL（载文中心的六个来源），
       仅靠 currentPage 判定会让所有子项同时高亮，因此再比对页面实例的 currentSource。 */
    readonly property bool sourceMatched: {
        if (itemData.sourceKey === undefined) return true
        var instance = navigationView.currentPageInstance
        if (!instance || instance.currentSource === undefined) return false
        return String(instance.currentSource) === String(itemData.sourceKey)
    }

    highlighted: String(navigationBar.currentPage) === String(itemData.page) && sourceMatched

    height: 40

    focusPolicy: collapsed ? Qt.NoFocus : Qt.StrongFocus  // to get keyboard focus

    // accessibility
    FocusIndicator {
        control: parent
        anchors.margins: 2
    }

    width: parent ? parent.width : 200

    background: Rectangle {
        id: itemBg
        anchors.fill: parent
        anchors.topMargin: 2
        anchors.bottomMargin: 2
        clip: true
        radius: Theme.currentTheme.appearance.buttonRadius / 2
        color: pressed
            ? Theme.currentTheme.colors.subtleTertiaryColor
            : (root.highlighted || root.hovered)
                ? Theme.currentTheme.colors.subtleSecondaryColor
                : Theme.currentTheme.colors.subtleColor

        Row {
            id: left
            spacing: 16
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            anchors.leftMargin: 11 + 34
            anchors.topMargin: 6
            anchors.bottomMargin: 8

            IconWidget {
                id: icon
                anchors.verticalCenter: parent.verticalCenter
                size: itemData.size !== undefined ? itemData.size : (itemData.icon || itemData.source ? 19 : 0)
                icon: itemData.icon || ""
                source: itemData.source || ""
                enableColorOverlay: itemData.enableColorOverlay || false
            }

            Text {
                id: text
                anchors.verticalCenter: parent.verticalCenter
                typography: Typography.Body
                text: itemData.title
                clip: true
                opacity: navigationBar.collapsed ? 0 : 1
                wrapMode: Text.NoWrap
                horizontalAlignment: Text.AlignLeft
                elide: Text.ElideRight
                width: itemBg.width - parent.anchors.leftMargin - x - 10

                Behavior on x {
                    NumberAnimation {
                        duration: Utils.appearanceSpeed
                        easing.type: Easing.InOutQuint
                    }
                }

                Behavior on opacity {
                    NumberAnimation {
                        duration: Utils.appearanceSpeed
                    }
                }
            }
        }

        Indicator {
            id: indicator
            x: left.x - 11
            y: root.height / 2 - indicator.height / 2 -2
            currentItemHeight: root.height
            visible: highlighted ? 1 : 0
            width: 3
        }

        Behavior on color {
            ColorAnimation {
                duration: Utils.appearanceSpeed
                easing.type: Easing.InOutQuart
            }
        }
    }

    onClicked: {
        if (!itemData.page || !currentPage) return

        var nav = navigationView
        /* 六个来源共用同一页面实例：若该页已是当前页，safePush 会因 currentPage 相同而早退，
           所以要先在缓存实例上切好来源，再 push 保证页面被激活。 */
        if (itemData.sourceKey !== undefined) {
            var instance = nav.pageInstances[nav.normalizeKeyFromPage(itemData.page)]
            if (instance) {
                if (instance.active && instance.currentSource !== undefined)
                    instance.currentSource = itemData.sourceKey
                else
                    instance.initialSource = itemData.sourceKey
            }
        }

        if (!root.highlighted || itemData.sourceKey !== undefined) {
            // 记录上一次的索引
            nav.safePush(itemData.page, false, false,
                itemData.sourceKey !== undefined ? { initialSource: itemData.sourceKey } : {})
        }
    }
}
