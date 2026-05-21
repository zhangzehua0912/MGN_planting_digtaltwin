from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from subpage._2_swpage_activeinfo import ActiveInfoWidget

class SectionCard(QFrame):
    """
    @description 子页面分区卡片，统一处理标题和内容样式。
    """

    def __init__(self, title: str, placeholder: str = "", body_widget=None, parent=None):
        super().__init__(parent)
        self.setStyleSheet(
            """
            SectionCard {
                border: 1px solid #1c3659;
                border-radius: 4px;
                background-color: #0d1b2a;
            }
            QLabel#section_title {
                color: #4df0ff;
                font-size: 16px;
                font-weight: bold;
                padding: 2px 0;
            }
            QLabel#section_body {
                color: #ffffff;
                font-size: 14px;
                border: 1px dashed #2b558c;
                border-radius: 4px;
                background-color: #102338;
                padding: 12px;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)

        title_label = QLabel(title)
        title_label.setObjectName("section_title")
        layout.addWidget(title_label)

        self.body_label = None
        if body_widget is None:
            self.body_label = QLabel(placeholder)
            self.body_label.setObjectName("section_body")
            self.body_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(self.body_label)
        else:
            layout.addWidget(body_widget)


class SwitchDisplayPage(QWidget):
    """
    @description 切换页面，下方区域按 3:7 分配。
    """

    def __init__(self, get_run_time_callback=None, parent=None):
        """
        @param parent: 父级窗口对象。
        """
        super().__init__(parent)
        self._get_run_time_callback = get_run_time_callback
        self.setStyleSheet("background-color: #0b1426;")

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(15, 10, 15, 15)
        root_layout.setSpacing(10)

        self.info_card = SectionCard("信息栏", "展示时间将与面板 6 的“时间(s)”保持一致。")
        self.active_info_widget = ActiveInfoWidget(run_time_seconds=self._read_run_time_seconds(), auto_play=False)
        display_card = SectionCard("展示栏", body_widget=self.active_info_widget)

        root_layout.addWidget(self.info_card, stretch=3)
        root_layout.addWidget(display_card, stretch=7)

    def _read_run_time_seconds(self):
        """
        /**
         * @description 从回调读取时间输入值并转换为秒数
         * @returns {float} 有效的运行时间秒数
         */
        """
        if self._get_run_time_callback is None:
            return 120.0
        try:
            value = float(self._get_run_time_callback())
            if value > 0:
                return value
        except (TypeError, ValueError):
            pass
        return 120.0

    def refresh_by_input_time(self):
        """
        /**
         * @description 根据输入面板时间刷新信息栏和展示栏
         * @returns {None}
         */
        """
        run_time_seconds = self._read_run_time_seconds()
        if self.info_card.body_label is not None:
            self.info_card.body_label.setText(f"当前展示运行时间：{run_time_seconds:.1f}s")
        self.active_info_widget.set_run_time_seconds(run_time_seconds)

    def start_playback_by_input_time(self):
        """
        /**
         * @description 使用输入面板时间启动展示栏播放
         * @returns {None}
         */
        """
        run_time_seconds = self._read_run_time_seconds()
        if self.info_card.body_label is not None:
            self.info_card.body_label.setText(f"当前展示运行时间：{run_time_seconds:.1f}s（播放中）")
        self.active_info_widget.start_playback(run_time_seconds)
