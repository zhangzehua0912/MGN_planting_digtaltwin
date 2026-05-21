# panels/_3_panel_realtime_data.py

import math
from pathlib import Path

import numpy as np
import pyvista as pv
from pyvistaqt import QtInteractor
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ._scalar_range_bar import ScalarRangeBar


def _resolve_vtk_directory_for_panel(model_folder: Path) -> Path:
    """
    @description 解析用于 VTK 展示的目录：若 ``model_folder`` 顶层已有 *.vtk 则直接使用；
        否则对顶层 *.xpl 在 ``_vtk_from_xpl/<xpl主名>/`` 下生成或复用 VTK；
        若该子文件夹已存在且其中已有 *.vtk，则跳过转换直接复用。
    @param model_folder - result 等模型目录路径
    @returns {Path} 应遍历加载 *.vtk 的根目录
    """
    if not model_folder.is_dir():
        return model_folder
    if list(model_folder.glob("*.vtk")):
        return model_folder
    xpl_files = sorted(model_folder.glob("*.xpl"))
    if not xpl_files:
        return model_folder
    from function.XPL2vtk import read_XPL_type

    cache_root = model_folder / "_vtk_from_xpl"
    cache_root.mkdir(parents=True, exist_ok=True)
    for xpl_path in xpl_files:
        out_sub = cache_root / xpl_path.stem
        if out_sub.is_dir() and list(out_sub.glob("*.vtk")):
            continue
        out_sub.mkdir(parents=True, exist_ok=True)
        read_XPL_type(str(xpl_path), str(out_sub))
    return cache_root


def _load_combined_mesh_from_folder(folder: Path) -> pv.DataSet | None:
    """
    @description 从结果目录加载并合并全部 VTK 网格。
    @param folder - result 或含 xpl 的目录
    @returns {pv.DataSet | None}
    """
    vtk_root = _resolve_vtk_directory_for_panel(folder)
    vtk_files = sorted(vtk_root.rglob("*.vtk"))
    if not vtk_files:
        return None
    meshes = [pv.read(str(p)) for p in vtk_files]
    if len(meshes) == 1:
        return meshes[0]
    return pv.MultiBlock(meshes).combine()


class RealtimeDataPanel(QWidget):
    """
    实时数据 3D 图 (对应原区域 3)

    @description 计算完成后按「刷新时间」步进展示厚度场：
        第 k 步显示系数 ``min(1, k * 刷新时间 / 总时间)`` 乘以 VTK 标量。
    @param vtk_parent: QtInteractor 的父窗口
    @param model_file_path: 启动时预加载目录，None 表示空白，待计算后加载
    @property vtk_array1: 主界面可关闭/重置的 VTK 交互控件
    """

    def __init__(self, vtk_parent=None, model_file_path=None, parent=None, mesh_opacity=0.65):
        super().__init__(parent)
        self._mesh_opacity = max(0.0, min(1.0, float(mesh_opacity)))
        self._base_mesh: pv.DataSet | None = None
        self._primary_scalar: str | None = None
        self._step_index = 0
        self._step_count = 1
        self._total_time_s = 120.0
        self._refresh_interval_s = 10.0
        self._result_folder: Path | None = None
        self._playback_timer = QTimer(self)
        self._playback_timer.timeout.connect(self._on_playback_tick)
        self.setup_ui(vtk_parent, model_file_path)

    def setup_ui(self, vtk_parent, model_file_path):
        """
        @description 初始化 VTK 视图；默认不加载演示数据。
        @param vtk_parent: QtInteractor 父级
        @param model_file_path: 可选预加载目录
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        controls = QHBoxLayout()
        controls.setContentsMargins(8, 4, 8, 0)
        self._scalar_range_bar = ScalarRangeBar(self)
        self._scalar_range_bar.set_enabled(False)
        self._scalar_range_bar.rangeChanged.connect(self._on_scalar_range_changed)
        controls.addWidget(self._scalar_range_bar)
        layout.addLayout(controls)

        self.vtk_array1 = QtInteractor(vtk_parent)
        self.vtk_array1.set_background("#0d1b2a")
        layout.addWidget(self.vtk_array1, stretch=1)

        if model_file_path:
            folder = Path(model_file_path)
            if folder.is_dir():
                self.load_calculation_result(folder, 120.0, 10.0, auto_play=False)

    def stop_playback(self):
        """
        @description 停止步进动画定时器。
        @returns {None}
        """
        self._playback_timer.stop()

    def clear_view(self):
        """
        @description 清空 3D 视图。
        @returns {None}
        """
        self.stop_playback()
        self._base_mesh = None
        self._primary_scalar = None
        self._result_folder = None
        self._scalar_range_bar.set_enabled(False)
        self.vtk_array1.clear_actors()
        self.vtk_array1.set_background("#0d1b2a")
        self.vtk_array1.reset_camera()

    def load_calculation_result(
        self,
        folder_path,
        total_time_s: float,
        refresh_interval_s: float,
        *,
        auto_play: bool = True,
    ) -> bool:
        """
        @description 加载计算结果 VTK，并按刷新间隔步进显示厚度（乘以时间比例）。
        @param folder_path - ``result`` 等目录
        @param total_time_s - 总时间 (s)，来自面板 6「时间」
        @param refresh_interval_s - 刷新间隔 (s)，来自面板 6「刷新时间」
        @param auto_play - 是否自动开始步进播放
        @returns {bool} 是否加载成功
        """
        self.stop_playback()
        folder = Path(folder_path)
        if not folder.is_dir():
            print(f"区域3：找不到结果目录 {folder}")
            return False

        mesh = _load_combined_mesh_from_folder(folder)
        if mesh is None:
            print(f"区域3：目录中未找到 VTK {folder}")
            self.clear_view()
            return False

        self._base_mesh = mesh
        self._result_folder = folder
        names = list(mesh.array_names)
        self._primary_scalar = names[0] if names else None

        self._apply_timing(total_time_s, refresh_interval_s)
        self._step_index = 0
        self._update_scalar_range_from_mesh(
            self._base_mesh,
            self._primary_scalar,
            reset_sliders=True,
            vmin_default_zero=True,
        )

        self._show_step(self._step_index, adjust_view=True)
        self.vtk_array1.reset_camera()
        self.vtk_array1.render()

        if auto_play and self._step_count > 1:
            interval_ms = int(self._refresh_interval_s * 1000)
            self._playback_timer.start(interval_ms)
        return True

    def _apply_timing(self, total_time_s: float, refresh_interval_s: float):
        """
        @description 更新总时间与刷新间隔并重算步数。
        """
        self._total_time_s = max(float(total_time_s), 1e-6)
        self._refresh_interval_s = max(float(refresh_interval_s), 1e-6)
        self._step_count = max(1, math.ceil(self._total_time_s / self._refresh_interval_s))

    def refresh_playback(
        self,
        total_time_s: float | None = None,
        refresh_interval_s: float | None = None,
    ) -> bool:
        """
        @description 按面板 6「刷新」立即从第 0 步重播；不重置相机与标量滑条。
        @param total_time_s: 新的总时间 (s)，None 则沿用当前值
        @param refresh_interval_s: 新的刷新间隔 (s)，None 则沿用当前值
        @returns {bool} 是否已加载可播放数据
        """
        if self._base_mesh is None:
            return False

        if total_time_s is not None:
            self._total_time_s = max(float(total_time_s), 1e-6)
        if refresh_interval_s is not None:
            self._refresh_interval_s = max(float(refresh_interval_s), 1e-6)
        self._step_count = max(1, math.ceil(self._total_time_s / self._refresh_interval_s))

        self.stop_playback()
        self._step_index = 0
        self._show_step(self._step_index, adjust_view=False)
        self.vtk_array1.render()

        if self._step_count > 1:
            interval_ms = int(self._refresh_interval_s * 1000)
            self._playback_timer.start(interval_ms)
        return True

    def _step_scale_factor(self, step_index: int) -> float:
        """
        @description 第 step 步的厚度比例：``(step+1) * 刷新时间 / 总时间``，上限 1。
        @param step_index - 从 0 开始的步序号
        @returns {float}
        """
        factor = (step_index + 1) * self._refresh_interval_s / self._total_time_s
        return min(1.0, float(factor))

    def _scalar_array_limits(self, mesh: pv.DataSet, scalar_name: str | None, factor: float):
        """
        @description 当前步显示数组的 min/max（已乘时间比例）。
        @returns {tuple[float, float] | None}
        """
        if not scalar_name or scalar_name not in mesh.array_names:
            return None
        arr = np.asarray(mesh[scalar_name], dtype=np.float64) * factor
        finite = arr[np.isfinite(arr)]
        if finite.size == 0:
            return None
        return float(finite.min()), float(finite.max())

    def _update_scalar_range_from_mesh(
        self,
        mesh: pv.DataSet | None,
        scalar_name: str | None,
        *,
        factor: float = 1.0,
        reset_sliders: bool = True,
        vmin_default_zero: bool = False,
    ):
        """
        @description 根据当前网格标量刷新范围滑条。
        """
        if mesh is None:
            self._scalar_range_bar.set_enabled(False)
            return
        limits = self._scalar_array_limits(mesh, scalar_name, factor)
        if limits is None:
            self._scalar_range_bar.set_enabled(False)
            return
        self._scalar_range_bar.set_limits(
            *limits,
            reset_sliders=reset_sliders,
            vmin_default_zero=vmin_default_zero,
            vmax_default_ratio=0.5 if reset_sliders else None,
        )

    def _on_scalar_range_changed(self, _vmin: float, _vmax: float):
        """
        @description 拖动标量范围后重绘当前步。
        """
        if self._base_mesh is not None:
            self._show_step(self._step_index)

    def _show_step(self, step_index: int, *, adjust_view: bool = False):
        """
        @description 按当前步系数渲染合并后的 VTK 模型。
        @param step_index - 步序号
        @param adjust_view - 是否调整视角（仅首次加载时为 True）
        @returns {None}
        """
        if self._base_mesh is None:
            return

        factor = self._step_scale_factor(step_index)
        display = self._base_mesh.copy()

        self.vtk_array1.clear_actors()

        if self._primary_scalar and self._primary_scalar in display.array_names:
            base_arr = np.asarray(display[self._primary_scalar], dtype=np.float64).copy()
            display[self._primary_scalar] = base_arr * factor
            clim = self._scalar_range_bar.clim()
            self.vtk_array1.add_mesh(
                display,
                scalars=self._primary_scalar,
                cmap="jet",
                clim=clim,
                opacity=self._mesh_opacity,
                show_edges=False,
                scalar_bar_args={
                    "title": f"{self._primary_scalar} ({factor * 100:.0f}%)",
                    "color": "#4df0ff",
                    "shadow": True,
                    "font_family": "times",
                    "title_font_size": 15,
                    "label_font_size": 15,
                    "italic": False,
                    "fmt": "%.2f",
                },
            )
        else:
            self.vtk_array1.add_mesh(
                display,
                color="#d3d3b3",
                opacity=self._mesh_opacity,
                show_edges=False,
            )

        if adjust_view:
            self.vtk_array1.view_xy()

    def _on_playback_tick(self):
        """
        @description 定时器：推进到下一步，末步后停止。
        @returns {None}
        """
        if self._base_mesh is None:
            self.stop_playback()
            return

        if self._step_index >= self._step_count - 1:
            self.stop_playback()
            return

        self._step_index += 1
        self._show_step(self._step_index, adjust_view=False)
        self.vtk_array1.render()

    def close_vtk(self):
        """
        @description 停止动画并关闭 VTK 上下文。
        @returns {None}
        """
        self.stop_playback()
        if hasattr(self, "vtk_array1"):
            self.vtk_array1.close()
