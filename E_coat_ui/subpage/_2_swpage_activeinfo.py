import matplotlib.patches as patches
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.widgets import Slider
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QVBoxLayout, QWidget


def _get_position(t, progress_array, path_x, path_y):
    """
    /**
     * @description 根据进度值计算车辆在轨迹上的坐标
     * @param {float} t 当前进度（0~1）
     * @param {list[float]} progress_array 轨迹累计进度映射
     * @param {list[float]} path_x 轨迹 x 坐标
     * @param {list[float]} path_y 轨迹 y 坐标
     * @returns {tuple[float, float]} 车辆坐标 (x, y)
     */
    """
    x = np.interp(t, progress_array, path_x)
    y = np.interp(t, progress_array, path_y)
    return x, y


def build_activeinfo_figure(run_time_seconds):
    """
    /**
     * @description 构建可嵌入 Qt 的电泳展示图形对象
     * @param {float} run_time_seconds 运行总时长（秒）
     * @returns {tuple} (fig, controller) 图对象与控制器
     */
    """
    if run_time_seconds <= 0:
        raise ValueError("run_time_seconds 必须大于 0")

    fig = Figure(figsize=(14, 6), facecolor="#1a1a2e")
    ax = fig.add_subplot(111)
    fig.subplots_adjust(bottom=0.25)
    ax.set_facecolor("#1a1a2e")

    path_x = [0, 2, 14, 16]
    path_y = [5.5, 2.5, 2.5, 5.5]
    ax.plot(path_x, path_y, color="#ffb703", linewidth=2, linestyle="--", zorder=1)

    tank_side_margin = 1.5
    tank_left_bottom = min(path_x[1], path_x[2]) - tank_side_margin
    tank_right_bottom = max(path_x[1], path_x[2]) + tank_side_margin
    tank_bottom = 1.0
    tank_top = 5.0

    left_dy = path_y[1] - path_y[0]
    right_dy = path_y[3] - path_y[2]
    left_dx_per_dy = (path_x[1] - path_x[0]) / left_dy if left_dy != 0 else 0.0
    right_dx_per_dy = (path_x[3] - path_x[2]) / right_dy if right_dy != 0 else 0.0

    tank_height = tank_top - tank_bottom
    tank_left_top = tank_left_bottom + left_dx_per_dy * tank_height
    tank_right_top = tank_right_bottom + right_dx_per_dy * tank_height

    ax.plot([tank_left_top, tank_left_bottom], [tank_top, tank_bottom], color="#a0a0b0", linewidth=6, label="Tank")
    ax.plot([tank_left_bottom, tank_right_bottom], [tank_bottom, tank_bottom], color="#a0a0b0", linewidth=6)
    ax.plot([tank_right_bottom, tank_right_top], [tank_bottom, tank_top], color="#a0a0b0", linewidth=6)

    liquid_top = 4.5
    liquid_height = liquid_top - tank_bottom
    liquid_left_top = tank_left_bottom + left_dx_per_dy * liquid_height
    liquid_right_top = tank_right_bottom + right_dx_per_dy * liquid_height
    liquid = patches.Polygon(
        [
            (liquid_left_top, liquid_top),
            (tank_left_bottom, tank_bottom),
            (tank_right_bottom, tank_bottom),
            (liquid_right_top, liquid_top),
        ],
        closed=True,
        linewidth=0,
        edgecolor="none",
        facecolor="#0f4c81",
        alpha=0.6,
    )
    ax.add_patch(liquid)

    distances = [0]
    for i in range(1, len(path_x)):
        dist = np.sqrt((path_x[i] - path_x[i - 1]) ** 2 + (path_y[i] - path_y[i - 1]) ** 2)
        distances.append(distances[-1] + dist)
    total_dist = distances[-1]
    progress_array = [d / total_dist for d in distances]

    x0, y0 = _get_position(0.0, progress_array, path_x, path_y)
    body = patches.Rectangle((x0 - 0.8, y0 - 0.3), 1.6, 0.6, color="#e0e0e0", zorder=3)
    roof = patches.Rectangle((x0 - 0.4, y0 + 0.3), 0.8, 0.4, color="#e0e0e0", zorder=3)
    wheel1 = patches.Circle((x0 - 0.5, y0 - 0.3), 0.25, color="#222222", zorder=4)
    wheel2 = patches.Circle((x0 + 0.5, y0 - 0.3), 0.25, color="#222222", zorder=4)
    ax.add_patch(body)
    ax.add_patch(roof)
    ax.add_patch(wheel1)
    ax.add_patch(wheel2)

    anode_x_positions = np.arange(tank_left_bottom + 1.0, tank_right_bottom, 2.0)
    for i in anode_x_positions:
        ax.plot([i, i], [1.2, 2.2], color="#fb8500", linewidth=5)
        ax.text(i, 0.8, "+ (Anode)", color="#fb8500", fontsize=10, ha="center", weight="bold")

    tank_center_x = (tank_left_bottom + tank_right_bottom) / 2
    ax.text(tank_center_x, 3.4, "- (Cathode / Car Body)", color="#8ecae6", fontsize=10, ha="center", weight="bold")
    ax.text(tank_left_bottom - 0.8, 5.2, "ENTRY\n(Enter from Left)", color="white", fontsize=12, ha="center", weight="bold")
    ax.text(tank_center_x, 5.2, "ELECTROPHORESIS TANK\n(E-Coat Bath)", color="white", fontsize=14, ha="center", weight="bold")
    ax.text(tank_right_bottom + 0.8, 5.2, "EXIT\n(Exit to Right)", color="white", fontsize=12, ha="center", weight="bold")
    ax.text(tank_center_x, 4.2, "Liquid Level", color="#8ecae6", fontsize=12, ha="center", style="italic")

    ax.set_xlim(min(path_x + [tank_left_top, tank_left_bottom]) - 0.5, max(path_x + [tank_right_top, tank_right_bottom]) + 0.5)
    ax.set_ylim(0, 6)
    ax.axis("off")

    ax_slider = fig.add_axes([0.18, 0.055, 0.64, 0.012], facecolor="#060b1f")
    for spine in ax_slider.spines.values():
        spine.set_color("#2dd4ff")
        spine.set_linewidth(0.8)
    ax_slider.tick_params(left=False, labelleft=False, bottom=False, labelbottom=False)
    ax_slider.plot([0, 1], [0.5, 0.5], transform=ax_slider.transAxes, color="#1a3355", linewidth=1.5, alpha=0.8, zorder=0)
    progress_glow, = ax_slider.plot(
        [0, 0], [0.5, 0.5], transform=ax_slider.transAxes, color="#45f3ff", linewidth=2.8, alpha=0.95, solid_capstyle="round", zorder=1
    )

    slider = Slider(ax=ax_slider, label="Process Time ", valmin=0.0, valmax=1.0, valinit=0.0, color="#19d3ff")
    slider.track.set_facecolor("#0b1733")
    slider.track.set_alpha(0.9)
    slider.poly.set_facecolor("#1ce0ff")
    slider.poly.set_alpha(0.35)
    slider.vline.set_color("#8bf7ff")
    slider.vline.set_linewidth(1.6)
    if hasattr(slider, "_handle"):
        slider._handle.set_color("#b8fdff")
        slider._handle.set_markeredgecolor("#4ff1ff")
        slider._handle.set_markersize(8)
    slider.label.set_color("#8be9ff")
    slider.label.set_fontsize(9)
    slider.valtext.set_color("#d7faff")
    slider.valtext.set_fontsize(9)

    def update_time_text(progress):
        """
        /**
         * @description 更新进度条文本，显示当前时间/总时间
         * @param {float} progress 当前进度（0~1）
         * @returns {None}
         */
        """
        current_time = progress * run_time_seconds
        slider.valtext.set_text(f"{current_time:.1f}s / {run_time_seconds:.1f}s")

    def render(progress):
        x, y = _get_position(progress, progress_array, path_x, path_y)
        body.set_xy((x - 0.8, y - 0.3))
        roof.set_xy((x - 0.4, y + 0.3))
        wheel1.center = (x - 0.5, y - 0.3)
        wheel2.center = (x + 0.5, y - 0.3)
        progress_glow.set_data([0, progress], [0.5, 0.5])
        update_time_text(progress)
        fig.canvas.draw_idle()

    def on_slider_change(_):
        render(slider.val)

    update_time_text(slider.val)
    slider.on_changed(on_slider_change)

    controller = {
        "slider": slider,
    }
    return fig, controller


class ActiveInfoWidget(QWidget):
    """
    /**
     * @description 可嵌入页面的电泳展示组件
     * @param {float} run_time_seconds 运行总时长（秒）
     * @param {bool} auto_play 是否自动播放
     */
    """

    def __init__(self, run_time_seconds=120.0, auto_play=False, parent=None):
        super().__init__(parent)
        self._run_time_seconds = float(run_time_seconds)
        self._canvas = None
        self._controller = None
        self._fps = 30
        self._current_frame = 0
        self._total_frames = 2
        self._play_timer = QTimer(self)
        self._play_timer.timeout.connect(self._on_play_tick)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._layout = layout
        self.refresh_scene()
        if auto_play:
            self.start_playback()

    def set_run_time_seconds(self, run_time_seconds):
        """
        /**
         * @description 设置运行时间并刷新展示
         * @param {float} run_time_seconds 运行总时长（秒）
         * @returns {None}
         */
        """
        new_value = max(0.1, float(run_time_seconds))
        if abs(new_value - self._run_time_seconds) < 1e-9:
            return
        self._run_time_seconds = new_value
        self.refresh_scene(auto_play=False)

    def start_playback(self, run_time_seconds=None):
        """
        /**
         * @description 点击计算后启动播放，可选更新总时长
         * @param {float | None} run_time_seconds 可选运行总时长（秒）
         * @returns {None}
         */
        """
        if run_time_seconds is not None:
            self._run_time_seconds = max(0.1, float(run_time_seconds))
        self.refresh_scene()
        self._current_frame = 0
        self._total_frames = max(2, int(self._run_time_seconds * self._fps))
        self._play_timer.start(max(1, int(1000 / self._fps)))

    def refresh_scene(self):
        """
        /**
         * @description 重建图表场景并替换到当前控件中
         * @returns {None}
         */
        """
        self._play_timer.stop()
        self._controller = None

        if self._canvas is not None:
            self._layout.removeWidget(self._canvas)
            self._canvas.setParent(None)
            self._canvas.deleteLater()
            self._canvas = None

        fig, controller = build_activeinfo_figure(self._run_time_seconds)
        self._controller = controller
        self._canvas = FigureCanvas(fig)
        self._layout.addWidget(self._canvas)

    def _on_play_tick(self):
        """
        /**
         * @description 播放定时器帧更新，驱动滑块推进
         * @returns {None}
         */
        """
        if self._controller is None:
            self._play_timer.stop()
            return

        if self._current_frame >= self._total_frames:
            self._play_timer.stop()
            return

        progress = self._current_frame / (self._total_frames - 1)
        self._controller["slider"].set_val(progress)
        self._current_frame += 1