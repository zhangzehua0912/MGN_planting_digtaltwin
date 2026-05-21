# panels/_5_panel_point_thickness.py
import pyqtgraph as pg
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel


class PointThicknessPredictionPanel(QWidget):
    """
    点位厚度预测值折线图 (对应原区域 5)

    @property plot_line_right: 主界面可绑定的右侧趋势图控件
    """

    def __init__(self, initial_folder_name="", parent=None):
        super().__init__(parent)
        self.setup_ui(initial_folder_name)

    def setup_ui(self, initial_folder_name):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.folder_title_label = QLabel()
        self.folder_title_label.setStyleSheet("color: #4df0ff; font-size: 13px; font-weight: bold; padding: 4px 0;")
        self.set_selected_folder_name(initial_folder_name)
        layout.addWidget(self.folder_title_label)

        self.plot_line_right = pg.PlotWidget(background="#0d1b2a")
        self.plot_line_right.plot([12, 15, 15, 13, 9], pen="c")
        self.plot_line_right.plot([12.2, 14.8, 14.9, 12.5, 9.2], pen="g", name="背面")
        layout.addWidget(self.plot_line_right)

    def set_selected_folder_name(self, folder_name):
        if folder_name:
            self.folder_title_label.setText(f"当前零件：{folder_name}")
        else:
            self.folder_title_label.setText("当前零件：未选择")
