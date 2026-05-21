# panels/_6_panel_input.py
from typing import Dict, Optional

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QGridLayout
from PySide6.QtCore import Qt


class DataInputPanel(QWidget):
    """
    数据输入面板 (对应原区域 6)

    @param defaults: 可选，来自 config.ini [input_defaults] 的 time/current/bath/material
    """

    def __init__(self, parent=None, defaults: Optional[Dict[str, str]] = None):
        super().__init__(parent)
        self._defaults = defaults or {}
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)

        # 状态指示
        self.lbl_db_status = QLabel("● 链接成功")
        self.lbl_db_status.setStyleSheet("color: #00FF00; font-weight: bold; font-size: 14px;")
        layout.addWidget(self.lbl_db_status)

        # 输入表单 (栅格布局)
        form_layout = QGridLayout()
        input_style = """
            QLineEdit {
                background-color: #1c3659;
                color: #4df0ff;
                border: 1px solid #4df0ff;
                border-radius: 3px;
                padding: 4px;
            }
        """

        form_layout.addWidget(QLabel("时间 (s):"), 0, 0)
        self.in_time = QLineEdit(self._defaults.get("time", "120"))
        self.in_time.setStyleSheet(input_style)
        form_layout.addWidget(self.in_time, 0, 1)

        form_layout.addWidget(QLabel("电流(A):"), 0, 2)
        self.in_current = QLineEdit(self._defaults.get("current", "15.5"))
        self.in_current.setStyleSheet(input_style)
        form_layout.addWidget(self.in_current, 0, 3)

        form_layout.addWidget(QLabel("物料号:"), 0, 4)
        self.in_material = QLineEdit(self._defaults.get("material", "MAT-2024"))
        self.in_material.setStyleSheet(input_style)
        form_layout.addWidget(self.in_material, 0, 5)

        form_layout.addWidget(QLabel("槽液号:"), 1, 0)
        self.in_bath = QLineEdit(self._defaults.get("bath", "GLB-01"))
        self.in_bath.setStyleSheet(input_style)
        form_layout.addWidget(self.in_bath, 1, 1)

        form_layout.addWidget(QLabel("电导率:"), 1, 2)
        self.in_ele_cond = QLineEdit(self._defaults.get("electrical_conductivity", ""))
        self.in_ele_cond.setStyleSheet(input_style)
        form_layout.addWidget(self.in_ele_cond, 1, 3)

        form_layout.addWidget(QLabel("刷新时间(s):"), 1, 4)
        _refresh_default = self._defaults.get(
            "refresh_time", self._defaults.get("solids", "10")
        )
        self.in_refresh_time = QLineEdit(str(_refresh_default))
        self.in_refresh_time.setStyleSheet(input_style)
        form_layout.addWidget(self.in_refresh_time, 1, 5)

        # form_layout.addWidget(QLabel("灰分(%):"), 2, 0)
        # self.in_ash_content = QLineEdit(self._defaults.get("ash_content", ""))
        # self.in_ash_content.setStyleSheet(input_style)
        # form_layout.addWidget(self.in_ash_content, 2, 1)

        # form_layout.addWidget(QLabel("温度(°C):"), 2, 2)
        # self.in_temperature = QLineEdit(self._defaults.get("temperature", ""))
        # self.in_temperature.setStyleSheet(input_style)
        # form_layout.addWidget(self.in_temperature, 2, 3)

        # form_layout.addWidget(QLabel("pH值:"), 2, 4)
        # self.in_phv = QLineEdit(self._defaults.get("ph_value", ""))
        # self.in_phv.setStyleSheet(input_style)
        # form_layout.addWidget(self.in_phv, 2, 5)

        layout.addLayout(form_layout)
        layout.addStretch()
        # 操作按钮
        btn_layout = QHBoxLayout()
        btn_style = """
            QPushButton {
                background-color: #1a365d; 
                color: white; 
                border: 1px solid #1f77b4; 
                border-radius: 3px;
                padding: 5px;
            }
            QPushButton:hover { background-color: #2b558c; }
        """

        # 定义为实例属性，方便外部调用绑定事件
        self.btn_import = QPushButton("导入")
        self.btn_confirm = QPushButton("确认")
        self.btn_calculate = QPushButton("计算")
        self.btn_refresh = QPushButton("刷新")


        for btn in [self.btn_import, self.btn_confirm, self.btn_calculate, self.btn_refresh]:
            btn.setStyleSheet(btn_style)
            btn.setCursor(Qt.PointingHandCursor)
            btn_layout.addWidget(btn)

        layout.addLayout(btn_layout)

    def get_total_time_seconds(self) -> float:
        """
        @description 读取工艺总时间 (s)。
        @returns {float}
        """
        try:
            value = float(self.in_time.text().strip())
            if value > 0:
                return value
        except ValueError:
            pass
        return 120.0

    def get_refresh_interval_seconds(self) -> float:
        """
        @description 读取 VTK 步进刷新间隔 (s)。
        @returns {float}
        """
        try:
            value = float(self.in_refresh_time.text().strip())
            if value > 0:
                return value
        except ValueError:
            pass
        return 10.0