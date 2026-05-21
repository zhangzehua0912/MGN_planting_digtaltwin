# panels/_2_panel_thickness_trend.py
import numpy as np
import pyqtgraph as pg
from PySide6.QtWidgets import QWidget, QVBoxLayout


class ThicknessTrendPanel(QWidget):
    """
    厚度趋势折线图 (对应原区域 2)

    @property plot_line_left: 主界面可绑定的左侧趋势图控件
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.plot_line_left = pg.PlotWidget(background="#0d1b2a")
        self.plot_line_left.plot(np.random.normal(14, 1, 18), pen="c")
        self.plot_line_left.plot(np.random.normal(13, 1, 18), pen="g", name="背面")
        layout.addWidget(self.plot_line_left)
