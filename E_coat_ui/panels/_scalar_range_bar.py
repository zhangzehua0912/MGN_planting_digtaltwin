"""
@description VTK 标量显示范围：双滑条拖动限制 color map 的 clim。
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSlider,
    QWidget,
)

_SLIDER_STEPS = 1000


class ScalarRangeBar(QWidget):
    """
    @description 最小/最大双滑条；可将默认下限设为 0，且最小值仍可拖动修改。
    @signal rangeChanged(float, float): 当前 clim (vmin, vmax)
    """

    rangeChanged = Signal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data_min = 0.0
        self._data_max = 1.0
        self._block_signals = False
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        title = QLabel("标量范围:")
        title.setStyleSheet("color: #4df0ff; font-weight: bold; font-size: 11px;")
        layout.addWidget(title)

        min_lbl = QLabel("最小")
        min_lbl.setStyleSheet("color: #a0b8d0; font-size: 11px;")
        layout.addWidget(min_lbl)

        self._slider_min = QSlider(Qt.Orientation.Horizontal)
        self._slider_min.setRange(0, _SLIDER_STEPS)
        self._slider_min.setValue(0)
        self._slider_min.setFixedWidth(90)
        self._slider_min.setStyleSheet(self._slider_style())
        self._slider_min.valueChanged.connect(self._on_slider_changed)
        layout.addWidget(self._slider_min)

        self._lbl_vmin = QLabel("0.00")
        self._lbl_vmin.setFixedWidth(52)
        self._lbl_vmin.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._lbl_vmin.setStyleSheet("color: #ffffff; font-size: 11px;")
        layout.addWidget(self._lbl_vmin)

        max_lbl = QLabel("最大")
        max_lbl.setStyleSheet("color: #a0b8d0; font-size: 11px;")
        layout.addWidget(max_lbl)

        self._slider_max = QSlider(Qt.Orientation.Horizontal)
        self._slider_max.setRange(0, _SLIDER_STEPS)
        self._slider_max.setValue(_SLIDER_STEPS)
        self._slider_max.setFixedWidth(90)
        self._slider_max.setStyleSheet(self._slider_style())
        self._slider_max.valueChanged.connect(self._on_slider_changed)
        layout.addWidget(self._slider_max)

        self._lbl_vmax = QLabel("1.00")
        self._lbl_vmax.setFixedWidth(52)
        self._lbl_vmax.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._lbl_vmax.setStyleSheet("color: #ffffff; font-size: 11px;")
        layout.addWidget(self._lbl_vmax)

        layout.addStretch()

    @staticmethod
    def _slider_style() -> str:
        return """
            QSlider::groove:horizontal {
                height: 6px;
                background: #1c3659;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                width: 12px;
                margin: -5px 0;
                background: #4df0ff;
                border: 1px solid #2b558c;
                border-radius: 6px;
            }
            QSlider::sub-page:horizontal { background: #2b558c; border-radius: 3px; }
            QSlider::add-page:horizontal { background: #1c3659; border-radius: 3px; }
        """

    def _pos_to_value(self, pos: int) -> float:
        if _SLIDER_STEPS <= 0:
            return self._data_min
        t = pos / _SLIDER_STEPS
        return self._data_min + t * (self._data_max - self._data_min)

    def _value_to_pos(self, value: float) -> int:
        span = self._data_max - self._data_min
        if span <= 0:
            return 0
        t = (value - self._data_min) / span
        return int(max(0, min(_SLIDER_STEPS, round(t * _SLIDER_STEPS))))

    def clim(self) -> tuple[float, float]:
        """
        @description 当前 color map 上下限。
        @returns {tuple[float, float]} (vmin, vmax)
        """
        vmin = self._pos_to_value(self._slider_min.value())
        vmax = self._pos_to_value(self._slider_max.value())
        if vmin > vmax:
            vmin, vmax = vmax, vmin
        if vmax - vmin < 1e-12:
            vmax = vmin + 1e-6
        return vmin, vmax

    def set_enabled(self, enabled: bool):
        """
        @description 启用/禁用滑条（无标量数据时）。
        @param enabled: 是否可用
        """
        self._slider_min.setEnabled(enabled)
        self._slider_max.setEnabled(enabled)

    def set_limits(
        self,
        data_min: float,
        data_max: float,
        *,
        reset_sliders: bool = True,
        vmin_default_zero: bool = False,
        vmax_default_ratio: float | None = None,
    ):
        """
        @description 根据数据范围设置滑条映射区间。
        @param data_min: 数据实际最小值
        @param data_max: 数据实际最大值
        @param reset_sliders: 是否重置滑条位置
        @param vmin_default_zero: 重置时是否将最小滑条默认放在 0（仍可拖动）
        @param vmax_default_ratio: 重置时最大滑条默认位置，为数据最大值的比例（如 0.7 表示 70%）
        """
        lo = float(data_min)
        hi = float(data_max)
        if hi < lo:
            lo, hi = hi, lo
        if abs(hi - lo) < 1e-12:
            hi = lo + 1.0

        self._data_min = min(0.0, lo)
        self._data_max = hi
        self._block_signals = True
        if reset_sliders:
            if vmin_default_zero:
                self._slider_min.setValue(self._value_to_pos(0.0))
            else:
                self._slider_min.setValue(self._value_to_pos(lo))
            if vmax_default_ratio is not None:
                ratio = max(0.0, min(1.0, float(vmax_default_ratio)))
                vmax_init = hi * ratio
                vmin_pos = self._slider_min.value()
                max_pos = max(vmin_pos + 1, self._value_to_pos(vmax_init))
                self._slider_max.setValue(max_pos)
            else:
                self._slider_max.setValue(_SLIDER_STEPS)
        else:
            self._slider_min.setValue(
                self._value_to_pos(self._pos_to_value(self._slider_min.value()))
            )
            self._slider_max.setValue(
                self._value_to_pos(self._pos_to_value(self._slider_max.value()))
            )
        self._block_signals = False
        self._update_labels()
        self.set_enabled(True)

    def _update_labels(self):
        vmin, vmax = self.clim()
        self._lbl_vmin.setText(f"{vmin:.3g}")
        self._lbl_vmax.setText(f"{vmax:.3g}")

    def _on_slider_changed(self, _value: int):
        if self._block_signals:
            return
        if self._slider_min.value() > self._slider_max.value():
            sender = self.sender()
            if sender is self._slider_min:
                self._slider_max.setValue(self._slider_min.value())
            else:
                self._slider_min.setValue(self._slider_max.value())
        self._update_labels()
        vmin, vmax = self.clim()
        self.rangeChanged.emit(vmin, vmax)
