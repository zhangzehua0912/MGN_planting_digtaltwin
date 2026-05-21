# panels/_9_production_edit_dialog.py
"""
生产信息编辑对话框：用于在界面中修改生产信息栏各字段。
"""
from typing import Dict

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QVBoxLayout,
)

from dataconfig.config_loader import PRODUCTION_KEYS

_FIELD_LABELS: Dict[str, str] = {
    "bath_info": "槽液信息",
    "mat_info": "物料号",
    "cur_info": "当前电流",
    "time_info": "经历时间",
    "done": "完成数量",
    "pending": "待确认",
    "abnormal": "异常数量",
    "run_status": "设备状态",
}


class ProductionEditDialog(QDialog):
    """
    以表单形式编辑生产信息各字段。

    @param initial: 与 PRODUCTION_KEYS 对应的当前文案
    """

    def __init__(self, initial: Dict[str, str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("编辑生产信息")
        self.setMinimumWidth(420)
        self._fields: Dict[str, QLineEdit] = {}

        root = QVBoxLayout(self)
        form = QFormLayout()
        input_style = """
            QLineEdit {
                background-color: #1c3659;
                color: #4df0ff;
                border: 1px solid #4df0ff;
                border-radius: 3px;
                padding: 4px;
            }
        """
        for key in PRODUCTION_KEYS:
            le = QLineEdit(initial.get(key, ""))
            le.setStyleSheet(input_style)
            self._fields[key] = le
            form.addRow(_FIELD_LABELS.get(key, key), le)
        root.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def result_dict(self) -> Dict[str, str]:
        """@returns 用户确认后的字段字典。"""
        return {k: w.text().strip() for k, w in self._fields.items()}
