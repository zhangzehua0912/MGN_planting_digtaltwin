import numpy as np
import pyvista as pv
from pyvistaqt import QtInteractor
from PySide6.QtWidgets import (QWidget, QVBoxLayout,QHBoxLayout,
                               QComboBox, QPushButton, QLabel)
from pathlib import Path
from PySide6.QtCore import Qt

from ._3_panel_realtime_data import _resolve_vtk_directory_for_panel
from ._scalar_range_bar import ScalarRangeBar


class FinalResultPanel(QWidget):
    """ 最终预测结果显示 (对应原区域 8)"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.mesh = None
        self.setup_ui()

    def setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(5)
        # ========================================
        # 1. 顶部控制栏 (下拉框 + 重置按钮)
        # ========================================
        controls_layout = QHBoxLayout()
        controls_layout.setContentsMargins(10, 5, 10, 0)
        # 标签
        lbl_select = QLabel("数据场:")
        lbl_select.setStyleSheet("color: #4df0ff; font-weight: bold;")
        controls_layout.addWidget(lbl_select)

        # 下拉框
        self.combo_box = QComboBox()
        self.combo_box.setStyleSheet("""
                    QComboBox {
                        background-color: #1c3659;
                        color: #ffffff;
                        border: 1px solid #4df0ff;
                        border-radius: 3px;
                        padding: 4px;
                        min-width: 150px;
                    }
                    QComboBox::drop-down { border: none; }
                    QComboBox QAbstractItemView {
                        background-color: #0d1b2a;
                        color: white;
                        selection-background-color: #2b558c;
                    }
                """)
        self.combo_box.setCursor(Qt.PointingHandCursor)
        self.combo_box.setFixedWidth(100)
        self.combo_box.currentTextChanged.connect(self.on_scalar_changed)
        controls_layout.addWidget(self.combo_box)

        controls_layout.addStretch()

        # 重置视图按钮
        self.btn_reset_view = QPushButton("⟲刷新")
        self.btn_reset_view.setFixedWidth(80)
        self.btn_reset_view.setStyleSheet("""
                    QPushButton {
                        background-color: #1a365d; 
                        color: white; 
                        border: 1px solid #1f77b4; 
                        border-radius: 3px;
                        padding: 5px 15px;
                        font-weight: bold;
                    }
                    QPushButton:hover { background-color: #2b558c; }
                """)
        self.btn_reset_view.setCursor(Qt.PointingHandCursor)
        self.btn_reset_view.clicked.connect(self.reset_camera_view)
        controls_layout.addWidget(self.btn_reset_view)

        self.main_layout.addLayout(controls_layout)

        range_layout = QHBoxLayout()
        range_layout.setContentsMargins(10, 0, 10, 0)
        self._scalar_range_bar = ScalarRangeBar(self)
        self._scalar_range_bar.set_enabled(False)
        self._scalar_range_bar.rangeChanged.connect(self._on_scalar_range_changed)
        range_layout.addWidget(self._scalar_range_bar)
        self.main_layout.addLayout(range_layout)

        # ========================================
        # 2. PyVista 3D 渲染窗口
        # ========================================
        self.vtk_widget = QtInteractor(self)
        self.vtk_widget.set_background("#0d1b2a")
        self.main_layout.addWidget(self.vtk_widget, stretch=1)
        self._show_idle_placeholder()

    def _show_idle_placeholder(self):
        """
        @description 初始/无结果时的空白视图，不加载任何模型。
        @returns {None}
        """
        self.mesh = None
        self._scalar_range_bar.set_enabled(False)
        self.vtk_widget.clear_actors()
        self.combo_box.blockSignals(True)
        self.combo_box.clear()
        self.combo_box.addItem("暂无数据")
        self.combo_box.blockSignals(False)
        self.vtk_widget.reset_camera()

    def load_vtk_file(self, folder_path):
        """
        @description 从 ``result`` 目录解析 VTK：支持顶层直接放 *.vtk，或顶层 *.xpl（经 ``_resolve_vtk_directory_for_panel`` 转缓存）；
            在解析根目录下递归收集 ``*.vtk`` 并合并为一个模型。
        """
        folder = Path(folder_path)
        if not folder.exists() or not folder.is_dir():
            print(f"找不到目录: {folder_path}。")
            self._show_error_placeholder("Folder Not Found")
            return

        vtk_root = _resolve_vtk_directory_for_panel(folder)
        vtk_files = sorted(vtk_root.rglob("*.vtk"))
        if not vtk_files:
            print(f"目录中未找到 .vtk 文件: {folder_path}。")
            self._show_error_placeholder("No VTK Files")
            return

        try:
            meshes = [pv.read(str(vtk_file)) for vtk_file in vtk_files]
            self.mesh = pv.MultiBlock(meshes).combine()
            array_names = self.mesh.array_names

            self.combo_box.blockSignals(True)
            self.combo_box.clear()
            if array_names:
                self.combo_box.addItems(array_names)
                self.combo_box.addItem("无数据 (纯色)")
            else:
                self.combo_box.addItem("未检测到数据场")
            self.combo_box.blockSignals(False)

            current_scalar = self.combo_box.currentText()
            self._update_scalar_range_for_scalar(current_scalar)
            self.render_mesh(current_scalar)
            self.reset_camera_view()
        except Exception as e:
            print(f"解析 VTK 目录时发生错误: {e}")
            self._show_error_placeholder("Folder Parse Error")

    def on_scalar_changed(self, scalar_name):
        """当下拉框选项改变时触发"""
        self._update_scalar_range_for_scalar(scalar_name)
        self.render_mesh(scalar_name)

    def _on_scalar_range_changed(self, _vmin: float, _vmax: float):
        """
        @description 拖动标量范围后重绘当前数据场。
        """
        if self.mesh is not None:
            self.render_mesh(self.combo_box.currentText())

    def _update_scalar_range_for_scalar(self, scalar_name: str):
        """
        @description 按当前数据场刷新范围滑条映射区间。
        """
        if self.mesh is None or not scalar_name or scalar_name not in self.mesh.array_names:
            self._scalar_range_bar.set_enabled(False)
            return
        arr = np.asarray(self.mesh[scalar_name], dtype=np.float64)
        finite = arr[np.isfinite(arr)]
        if finite.size == 0:
            self._scalar_range_bar.set_enabled(False)
            return
        self._scalar_range_bar.set_limits(
            float(finite.min()),
            float(finite.max()),
            reset_sliders=True,
            vmin_default_zero=True,
            vmax_default_ratio=0.6,
        )

    def render_mesh(self, scalar_name):
        """执行具体的渲染逻辑"""
        if self.mesh is None:
            return

        self.vtk_widget.clear_actors()  # 清除旧的网格和图例

        # 如果用户选择了有效的数据场
        if scalar_name and scalar_name in self.mesh.array_names:
            clim = self._scalar_range_bar.clim()
            self.vtk_widget.add_mesh(
                self.mesh,
                scalars=scalar_name,
                cmap="jet",
                clim=clim,
                show_edges=False,
                scalar_bar_args={"title": f"{scalar_name} (mm)",
                                 "color": "#4df0ff",  # 修改这里：改为你想要的字体颜色
                                 "shadow": True,  # 开启阴影，让文字在复杂背景下更清晰
                                 "font_family": "times",  # 字体类型
                                 "title_font_size": 12,
                                 "label_font_size": 12,  # 刻度数字字体大小（像素）
                                 "italic": False,  # 是否斜体
                                 "fmt": "%.2f",  # 数字格式
                                 }  # 添加颜色图例
            )
        else:
            # 如果文件无数据或用户选择了"无数据 (纯色)"
            self.vtk_widget.add_mesh(self.mesh, color="#d3d3b3", show_edges=False)

    def reset_camera_view(self):
        """重置 3D 视图相机"""
        if hasattr(self, 'vtk_widget'):
            self.vtk_widget.reset_camera()

    def _show_error_placeholder(self, text):
        """当文件读取失败时，显示一个红色的错误占位符，避免黑屏死机感"""
        self.vtk_widget.clear_actors()
        error_mesh = pv.Cube()
        self.vtk_widget.add_mesh(error_mesh, style="wireframe", color="red", line_width=2)
        # 在窗口中心显示红色错误提示文本
        self.vtk_widget.add_text(text, position="lower_edge", color="red", font_size=14)
        self.vtk_widget.reset_camera()


    def close_vtk(self):
        """安全关闭 VTK 渲染上下文，供主窗口的 closeEvent 调用"""
        if hasattr(self, 'vtk_widget'):
            self.vtk_widget.close()

