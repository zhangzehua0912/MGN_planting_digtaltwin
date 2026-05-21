# panels/_1_panel_qualification_bar.py
import pyqtgraph as pg
from PySide6.QtWidgets import QWidget, QVBoxLayout


class QualificationBarPanel(QWidget):
    """
    电泳数据预测合格率柱状图 (对应原区域 1)

    @property plot_bar: 主界面可绑定的柱状图控件
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 1. 创建 PlotWidget 并设置背景
        self.plot_bar = pg.PlotWidget(background="#0d1b2a")
        self.plot_bar.setAntialiasing(True)  # 开启抗锯齿，使线条更平滑

        # 2. 获取 PlotItem 并配置坐标轴
        plot_item = self.plot_bar.getPlotItem()
        plot_item.hideAxis("bottom")  # 隐藏 X 轴（因为没有具体标签）

        # 配置 Y 轴
        y_axis = plot_item.getAxis("left")
        y_axis.setPen("#4df0ff")  # 轴线颜色
        y_axis.setTextPen("#4df0ff")  # 刻度文字颜色
        y_axis.setStyle(
            tickLength=-5,  # 刻度线长度（负值表示向内）
            autoExpandTextSpace=False
        )

        # 设置 Y 轴范围（留出顶部空间显示数值）
        plot_item.setYRange(90, 100)

        # 3. 创建柱状图数据
        x_values = [1, 2, 3, 4, 5]
        target_heights = [99.6, 99.8, 96.8, 95.1, 99.9]

        # 4. 创建 BarGraphItem
        # 使用渐变色刷子
        gradient = pg.QtGui.QLinearGradient(0, 0, 0, 1)
        gradient.setColorAt(0, "#4df0ff")  # 顶部颜色
        gradient.setColorAt(1, "#1f77b4")  # 底部颜色
        brush = pg.QtGui.QBrush(gradient)

        bar_item = pg.BarGraphItem(
            x=x_values,
            height=target_heights,
            width=0.3,
            brush=brush,
            pen=None  # 无边框
        )
        plot_item.addItem(bar_item)

        # 5. 添加数值标签（在柱状图顶部）
        for i, (x, h) in enumerate(zip(x_values, target_heights)):
            text = pg.TextItem(
                text=f"{h}%",
                color="#4df0ff",
                anchor=(0.5, 1.5)  # 锚点在柱子顶部上方
            )
            text.setPos(x, h)
            plot_item.addItem(text)

        # 6. 添加标题
        plot_item.setTitle(
            "电泳合格率预测",
            color="#4df0ff",
            size="12pt",
            bold=True
        )

        layout.addWidget(self.plot_bar)
