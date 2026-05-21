# panels/_4_panel_current_part.py
import pyvista as pv
from pyvistaqt import QtInteractor
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QLabel, QCheckBox
from PySide6.QtCore import Signal
from pathlib import Path
import configparser

class CurrentPartPanel(QWidget):
    folderChanged = Signal(str)

    """
    当前零部件 3D 预览 (对应原区域 4)
    @param vtk_parent: QtInteractor 的父窗口，一般为 QMainWindow
    @property vtk_single: 主界面可绑定重置视图的 VTK 交互控件
    """

    def __init__(self, vtk_parent=None, parent=None):
        super().__init__(parent)
        self.current_mesh_actors = []
        self.folders = []
        self.setup_ui(vtk_parent)
        self.setup_connections()
        self.scan_folders()
        self.load_first_folder()

    def setup_ui(self, vtk_parent):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # 顶部选择框
        top_layout = QHBoxLayout()
        top_layout.addWidget(QLabel("选择微观部位:"))
        self.folder_combo = QComboBox()
        top_layout.addWidget(self.folder_combo)
        top_layout.addStretch()

        # show_edges 选择按钮
        self.show_edges_checkbox = QCheckBox("显示网格")
        self.show_edges_checkbox.setChecked(False)
        top_layout.addWidget(self.show_edges_checkbox)
        main_layout.addLayout(top_layout)

        # VTK 视图
        self.vtk_single = QtInteractor(vtk_parent)
        self.vtk_single.set_background("#0d1b2a")
        main_layout.addWidget(self.vtk_single)

    def setup_connections(self):
        self.folder_combo.currentTextChanged.connect(self.on_folder_changed)
        self.show_edges_checkbox.stateChanged.connect(self.on_show_edges_changed)

    def _micro_vtk_base_path(self):
        """
        从 path_config.ini 读取 micro_vtk_4 路径，未读取到时使用默认路径。
        """
        config_paths = [
            Path.cwd() / "path_config.ini",
            Path(__file__).resolve().parents[1] / "path_config.ini",
        ]
        parser = configparser.ConfigParser(interpolation=None)
        for cfg_path in config_paths:
            if not cfg_path.is_file():
                continue
            parser.read(cfg_path, encoding="utf-8")
            if parser.has_option("path_vtk", "path_vtk_path"):
                raw = parser.get("path_vtk", "path_vtk_path", fallback="").strip()
                if raw:
                    return Path(raw)
        return Path("E_coat_ui/vtkModel/micro_vtk_file")

    def scan_folders(self):
        """扫描 micro_vtk_4 下的子文件夹"""
        base_path = self._micro_vtk_base_path()
        if not base_path.exists():
            return
        self.folders = [item.name for item in base_path.iterdir() if item.is_dir()]
        self.folders.sort()  # 排序以便一致
        self.folder_combo.clear()
        self.folder_combo.addItems(self.folders)

    def load_first_folder(self):
        """加载第一个文件夹（默认）"""
        if self.folders:
            self.load_folder(self.folders[0])
            self.folderChanged.emit(self.folders[0])

    def on_folder_changed(self, folder_name):
        """当选择框改变时加载对应的文件夹"""
        if folder_name:
            self.load_folder(folder_name)
            self.folderChanged.emit(folder_name)

    def on_show_edges_changed(self, value):
        """当显示边缘选择按钮状态改变时更新 VTK 视图"""
        self.load_folder(self.folder_combo.currentText())

    def load_folder(self, folder_name):
        """加载指定文件夹中的 VTK 文件"""
        # 清除之前加载的所有网格 actor
        for actor in self.current_mesh_actors:
            self.vtk_single.remove_actor(actor)
        self.current_mesh_actors = []

        base_path = self._micro_vtk_base_path()
        folder_path = base_path / folder_name
        vtk_files = sorted(folder_path.glob("*.vtk"), key=lambda p: p.name.lower())
        # 获取 show_edges 的状态
        show_edges = self.show_edges_checkbox.isChecked()

        if not vtk_files:
            # 如果没有 VTK 文件，显示一个占位符
            mesh = pv.Box(bounds=(-2, 2, -0.2, 0.2, -0.4, 0.4))
            actor = self.vtk_single.add_mesh(
                mesh,
                color="#d3d3b3",
                show_edges=show_edges,
            )
            self.current_mesh_actors.append(actor)
        else:
            # 同一目录下的多个 VTK 全部加载
            for vtk_file in vtk_files:
                mesh = pv.read(str(vtk_file))
                actor = self.vtk_single.add_mesh(
                    mesh,
                    color="#d3d3b3",
                    show_edges=show_edges,
                )
                self.current_mesh_actors.append(actor)
        # 重置相机以适合新网格
        self.vtk_single.reset_camera()
