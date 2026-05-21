# panels/_7_panel_info.py
from typing import Dict, Optional

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton
from PySide6.QtCore import Qt, Signal, QTimer


class ProductionInfoPanel(QWidget):
    """
    生产信息面板 (对应原区域 7)

    @param initial: 可选，由 config / JSON 加载的初始展示文案
    """

    VAL_STYLE = "color: #4df0ff; font-weight: bold;"
    PENDING_STYLE = "color: #ffaa00; font-weight: bold;"
    ABNORMAL_OK_STYLE = "color: #00FF00; font-weight: bold;"

    edit_requested = Signal()
    reload_requested = Signal()
    save_requested = Signal()

    def __init__(self, parent=None, initial: Optional[Dict[str, str]] = None):
        super().__init__(parent)
        self.setup_ui()
        if initial:
            self.apply_from_dict(initial)

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        info_grid = QGridLayout()

        # --- 第1行 ---
        info_grid.addWidget(QLabel("槽液信息:"), 0, 0)
        self.lbl_bath_info = QLabel("")
        self.lbl_bath_info.setStyleSheet(self.VAL_STYLE)
        info_grid.addWidget(self.lbl_bath_info, 0, 1)

        info_grid.addWidget(QLabel("物料号:"), 0, 2)
        self.lbl_mat_info = QLabel("")
        self.lbl_mat_info.setStyleSheet(self.VAL_STYLE)
        info_grid.addWidget(self.lbl_mat_info, 0, 3)

        # --- 第2行 ---
        info_grid.addWidget(QLabel("当前电流:"), 1, 0)
        self.lbl_cur_info = QLabel("")
        self.lbl_cur_info.setStyleSheet(self.VAL_STYLE)
        info_grid.addWidget(self.lbl_cur_info, 1, 1)

        info_grid.addWidget(QLabel("经历时间:"), 1, 2)
        self.lbl_time_info = QLabel("")
        self.lbl_time_info.setStyleSheet(self.VAL_STYLE)
        info_grid.addWidget(self.lbl_time_info, 1, 3)

        # --- 第3行 ---
        info_grid.addWidget(QLabel("完成数量:"), 2, 0)
        self.lbl_done = QLabel("")
        self.lbl_done.setStyleSheet(self.VAL_STYLE)
        info_grid.addWidget(self.lbl_done, 2, 1)

        info_grid.addWidget(QLabel("待确认:"), 2, 2)
        self.lbl_pending = QLabel("")
        self.lbl_pending.setStyleSheet(self.PENDING_STYLE)
        info_grid.addWidget(self.lbl_pending, 2, 3)

        # --- 第4行 ---
        info_grid.addWidget(QLabel("异常数量:"), 3, 0)
        self.lbl_abnormal = QLabel("")
        self.lbl_abnormal.setStyleSheet(self.ABNORMAL_OK_STYLE)
        info_grid.addWidget(self.lbl_abnormal, 3, 1)

        layout.addLayout(info_grid)
        layout.addStretch()

        # 生产数据操控（左对齐）
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 4, 0, 0)
        btn_style = (
            "QPushButton { background-color: #1a365d; color: #4df0ff; border: 1px solid #4df0ff; "
            "border-radius: 3px; padding: 4px 10px; font-size: 12px; }"
            "QPushButton:hover { background-color: #2b558c; }"
        )
        self.btn_edit_production = QPushButton("编辑生产数据")
        self.btn_reload_production = QPushButton("重载数据")
        self.btn_save_snapshot = QPushButton("保存快照")
        for b in (self.btn_edit_production, self.btn_reload_production, self.btn_save_snapshot):
            b.setStyleSheet(btn_style)
            b.setCursor(Qt.PointingHandCursor)
            btn_row.addWidget(b)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.btn_edit_production.clicked.connect(self.edit_requested.emit)
        self.btn_reload_production.clicked.connect(self.reload_requested.emit)
        self.btn_save_snapshot.clicked.connect(self.save_requested.emit)

        self.lbl_action_message = QLabel("")
        self.lbl_action_message.setStyleSheet("color: #88ccff; font-size: 11px;")
        # 固定提示区域高度，避免点击按钮后文本出现/消失导致布局挤压（下半部分上移）
        self.lbl_action_message.setFixedHeight(20)
        self.lbl_action_message.setWordWrap(False)
        self.lbl_action_message.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.lbl_action_message.setText("")  # 显式清空，确保初始布局稳定
        layout.addWidget(self.lbl_action_message)

        # 底部状态显示
        self.lbl_run_status = QLabel("")
        self.lbl_run_status.setAlignment(Qt.AlignCenter)
        self.lbl_run_status.setStyleSheet(
            "background-color: #004d00; color: #00FF00; font-size: 16px; font-weight: bold; padding: 5px; border-radius: 3px;"
        )
        layout.addWidget(self.lbl_run_status)

    def apply_from_dict(self, d: Dict[str, str]) -> None:
        """
        根据配置或快照字典更新界面。

        @param d: 键为 PRODUCTION_KEYS 子集或全集
        """
        mapping = [
            ("bath_info", self.lbl_bath_info, self.VAL_STYLE),
            ("mat_info", self.lbl_mat_info, self.VAL_STYLE),
            ("cur_info", self.lbl_cur_info, self.VAL_STYLE),
            ("time_info", self.lbl_time_info, self.VAL_STYLE),
            ("done", self.lbl_done, self.VAL_STYLE),
            ("pending", self.lbl_pending, self.PENDING_STYLE),
            ("abnormal", self.lbl_abnormal, self.ABNORMAL_OK_STYLE),
        ]
        for key, label, style in mapping:
            if key in d:
                label.setText(d[key])
                label.setStyleSheet(style)
        if "run_status" in d:
            self.lbl_run_status.setText(d["run_status"])

    def to_dict(self) -> Dict[str, str]:
        """@returns 当前界面上的生产信息，用于保存快照。"""
        return {
            "bath_info": self.lbl_bath_info.text(),
            "mat_info": self.lbl_mat_info.text(),
            "cur_info": self.lbl_cur_info.text(),
            "time_info": self.lbl_time_info.text(),
            "done": self.lbl_done.text(),
            "pending": self.lbl_pending.text(),
            "abnormal": self.lbl_abnormal.text(),
            "run_status": self.lbl_run_status.text(),
        }

    def flash_action_message(self, text: str, timeout_ms: int = 4000) -> None:
        """
        在面板内短暂显示操作提示（替代主窗口状态栏）。

        @param text: 提示文案
        @param timeout_ms: 自动清空时间，毫秒；0 表示不清空
        """
        self.lbl_action_message.setText(text)
        if timeout_ms > 0:
            QTimer.singleShot(timeout_ms, self.lbl_action_message.clear)
