# main.py-python3.10.20
import sys
import configparser
from pathlib import Path
from PySide6.QtWidgets import (QApplication, QDialog, QMainWindow, QWidget,
                               QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton)
from PySide6.QtCore import Qt, QTimer, QDateTime
from PySide6.QtGui import QPixmap, QIcon

# ================= 引入拆分出去的面板 =================

from dataconfig.config_loader import (
    get_input_defaults,
    load_config_parser,
    load_production_data,
    save_production_snapshot,
    snapshot_path,
)
from panels._1_panel_qualification_bar import QualificationBarPanel
from panels._2_panel_thickness_trend import ThicknessTrendPanel
from panels._3_panel_realtime_data import RealtimeDataPanel
from panels._4_panel_current_part import CurrentPartPanel
from panels._5_panel_point_thickness import PointThicknessPredictionPanel
from panels._6_panel_input import DataInputPanel
from panels._7_panel_info import ProductionInfoPanel
from panels._8_panel_final_result import FinalResultPanel
from panels._9_production_edit_dialog import ProductionEditDialog
from function.checkfile import check_model_files
from function.caculate import run_calculation

# from subpage.switch_page import SwitchDisplayPage  # 不使用切换子页


class PanelWidget(QFrame):
    """自定义带标题和边框的面板组件的基础框架"""
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            PanelWidget {
                border: 1px solid #1c3659;
                border-radius: 4px;
                background-color: #0d1b2a;
            }
            QLabel {
                color: white;
                font-weight: bold;
                padding: 5px;
            }
            QPushButton#panel_action_btn {
                background-color: #1a365d;
                color: #4df0ff;
                border: 1px solid #4df0ff;
                border-radius: 2px;
                font-size: 10px;
                padding: 2px 5px;
            }
            QPushButton#panel_action_btn:hover {
                background-color: #2b558c;
            }
        """)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.layout.setSpacing(5)

        # 标题行布局
        self.header_layout = QHBoxLayout()
        self.title_label = QLabel(f"| {title}")
        self.header_layout.addWidget(self.title_label)
        self.header_layout.addStretch()

        self.layout.addLayout(self.header_layout)

    def add_header_button(self, text, callback):
        """在标题栏右侧添加功能按钮"""
        btn = QPushButton(text)
        btn.setObjectName("panel_action_btn")
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(callback)
        self.header_layout.addWidget(btn)
        return btn

    def add_content(self, widget):
        self.layout.addWidget(widget)


class IndustrialDashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowIcon(QIcon('icon.png'))  # 替换为您的图标文件路径
        self.setWindowTitle("表面处理工艺驾驶舱")
        self.resize(1600, 900)
        self.setStyleSheet("background-color: #0b1426;")

        self._app_config = load_config_parser()
        _input_defaults = get_input_defaults(self._app_config)
        _production_initial = load_production_data(self._app_config)
        self._production_snapshot_path = snapshot_path(self._app_config)
        self._production_snapshot_signature = self._get_snapshot_signature()

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(15, 15, 15, 15)

        # ==========================================
        # 0.  顶部标题与控制栏
        # ==========================================
        self.header_frame = QWidget()
        header_layout = QHBoxLayout(self.header_frame)
        header_layout.setContentsMargins(0, 0, 0, 10)

        image_label = QLabel()
        _logo = Path(__file__).resolve().parent / "glb_white_logo.png"
        pixmap = QPixmap(str(_logo))
        if not pixmap.isNull():
            pixmap = pixmap.scaledToHeight(32, Qt.SmoothTransformation)
            image_label.setPixmap(pixmap)
        image_label.setFixedHeight(32)
        image_label.setScaledContents(True)
        header_layout.addWidget(image_label)

        header_layout.addStretch()

        self.title_label = QLabel("GLB表面处理工艺驾驶舱")
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setStyleSheet("color: #4df0ff; font-size: 28px; font-weight: bold; letter-spacing: 4px;")
        header_layout.addWidget(self.title_label)

        header_layout.addStretch()

        # 实时时间显示
        self.time_label = QLabel()
        self.time_label.setStyleSheet("color: #4df0ff; font-size: 16px; font-weight: bold; padding-right: 15px;")
        header_layout.addWidget(self.time_label)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)
        self.update_time()

        self.btn_fullscreen = QPushButton("⛶")
        self.btn_fullscreen.setFixedWidth(40)
        self.btn_fullscreen.setCursor(Qt.PointingHandCursor)
        self.btn_fullscreen.setStyleSheet("""
                    QPushButton { background-color: #1a365d; color: #4df0ff; border: 1px solid #4df0ff; border-radius: 4px; padding: 6px; font-weight: bold;}
                    QPushButton:hover { background-color: #2b558c; }
                """)
        self.btn_fullscreen.clicked.connect(self.toggle_fullscreen)
        header_layout.addWidget(self.btn_fullscreen)

        # self.btn_switch_page = QPushButton("切换页面")
        # self.btn_switch_page.setCursor(Qt.PointingHandCursor)
        # self.btn_switch_page.setStyleSheet("""
        #             QPushButton { background-color: #1a365d; color: #4df0ff; border: 1px solid #4df0ff; border-radius: 4px; padding: 6px 10px; font-weight: bold;}
        #             QPushButton:hover { background-color: #2b558c; }
        #         """)
        # self.btn_switch_page.clicked.connect(self.toggle_page)
        # header_layout.addWidget(self.btn_switch_page)

        main_layout.addWidget(self.header_frame)
        # self.stacked_pages = QStackedWidget()
        # main_layout.addWidget(self.stacked_pages, stretch=1)

        dashboard_page = QWidget()
        dashboard_layout = QVBoxLayout(dashboard_page)
        dashboard_layout.setContentsMargins(0, 0, 0, 0)
        dashboard_layout.setSpacing(10)

        # ==========================================
        # 主体布局：上半部 (7) + 下半部 (3)
        # ==========================================
        top_layout = QHBoxLayout()
        bottom_layout = QHBoxLayout()

        dashboard_layout.addLayout(top_layout, stretch=7)
        dashboard_layout.addLayout(bottom_layout, stretch=3)

        left_col = QVBoxLayout()
        center_col = QVBoxLayout()
        right_col = QVBoxLayout()

        top_layout.addLayout(left_col, stretch=2)
        top_layout.addLayout(center_col, stretch=4)
        top_layout.addLayout(right_col, stretch=2)

        # ++++++++++++++++++++++区域 1: 电镀合格率 (柱状图)++++++++++++++++++++++
        panel1 = PanelWidget("1-电镀数据预测合格率")
        self._panel1 = QualificationBarPanel()
        self.plot_bar = self._panel1.plot_bar
        panel1.add_content(self._panel1)
        left_col.addWidget(panel1)

        # +++++++++++++++++++区域 2: 厚度趋势图++++++++++++++++++++++
        panel2 = PanelWidget("2-厚度趋势图")
        self._panel2 = ThicknessTrendPanel()
        self.plot_line_left = self._panel2.plot_line_left
        panel2.add_content(self._panel2)
        left_col.addWidget(panel2)

        # ++++++++++++++++++++++区域 3: 实时数据与生产流程图++++++++++++++++++++++
        panel3 = PanelWidget("3-实时数据图")
        # 区域 3：计算完成后加载 result 并按刷新时间步进展示
        self._panel3 = RealtimeDataPanel(vtk_parent=self, model_file_path=None)
        self.vtk_array1 = self._panel3.vtk_array1
        panel3.add_content(self._panel3)
        center_col.addWidget(panel3)

        # ++++++++++++++++++++++区域 4: 当前零部件++++++++++++++++++++++
        panel4 = PanelWidget("4-当前零部件")
        panel4.add_header_button("Reset-View", self.reset_panel4_view)

        self._panel4 = CurrentPartPanel(vtk_parent=self)
        self.vtk_single = self._panel4.vtk_single
        panel4.add_content(self._panel4)
        right_col.addWidget(panel4)

        # ++++++++++++++++++++++区域 5: 点位厚度预测值++++++++++++++++++++++
        panel5 = PanelWidget("5-点位厚度预测值")
        #联动panel4中数据
        self._panel5 = PointThicknessPredictionPanel(
            initial_folder_name=self._panel4.folder_combo.currentText()
        )
        self._panel4.folderChanged.connect(self._panel5.set_selected_folder_name)
        self.plot_line_right = self._panel5.plot_line_right
        panel5.add_content(self._panel5)
        right_col.addWidget(panel5)

        # ==========================================
        # 下半部分：外部组件集成区
        # ==========================================

        # ++++++++++++++++++++++区域 6: 数据输入框++++++++++++++++++++++
        panel6 = PanelWidget("6-数据输入框")
        self.input_widget = DataInputPanel(defaults=_input_defaults)

        # [演示]：如何在主界面绑定外部组件的按钮事件
        self.input_widget.btn_calculate.clicked.connect(self.on_calculate_clicked)
        self.input_widget.btn_refresh.clicked.connect(self.on_refresh_realtime_clicked)
        panel6.add_content(self.input_widget)
        bottom_layout.addWidget(panel6, stretch=2)


        # ++++++++++++++++++++++区域 7: 信息显示框++++++++++++++++++++++
        panel7 = PanelWidget("7-生产信息")
        self.info_widget = ProductionInfoPanel(initial=_production_initial)
        self.info_widget.edit_requested.connect(self._on_production_edit)
        self.info_widget.reload_requested.connect(self._on_production_reload)
        self.info_widget.save_requested.connect(self._on_production_save_snapshot)
        panel7.add_content(self.info_widget)
        bottom_layout.addWidget(panel7, stretch=3)

        # ++++++++++++++++++++++区域 8: 最终预测结果显示++++++++++++++++++++++
        panel8 = PanelWidget("8-最终预测结果显示")
        self.final_result_widget = FinalResultPanel()
        panel8.add_content(self.final_result_widget)
        bottom_layout.addWidget(panel8, stretch=2)

        # ++++++++++++++++++++++区域 9: 状态栏++++++++++++++++++++++

        status_bar_frame = QFrame()
        status_bar_frame.setObjectName("main_status_bar")
        status_bar_frame.setFixedHeight(24)
        status_bar_frame.setStyleSheet("""
            QFrame#main_status_bar {
                border: 1px solid #1c3659;
                border-radius: 3px;
                background-color: #0d1b2a;
            }
            QLabel#main_status_text {
                color: #808080;
                font-size: 12px;
            }
            QPushButton#status_refresh_btn {
                background-color: transparent;
                color: #4df0ff;
                border: none;
                font-size: 11px;
                text-decoration: underline;
                padding: 0 6px;
            }
            QPushButton#status_refresh_btn:hover {
                color: #ffff00;
            }
        """)
        status_bar_layout = QHBoxLayout(status_bar_frame)
        status_bar_layout.setContentsMargins(8, 0, 8, 0)
        self.status_bar_label = QLabel("系统状态：就绪")
        self.status_bar_label.setObjectName("main_status_text")
        self.status_bar_label.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        status_bar_layout.addWidget(self.status_bar_label)
        self.status_refresh_btn = QPushButton("刷新")
        self.status_refresh_btn.setObjectName("status_refresh_btn")
        self.status_refresh_btn.setCursor(Qt.PointingHandCursor)
        self.status_refresh_btn.clicked.connect(self.refresh_model_status)
        status_bar_layout.addWidget(self.status_refresh_btn)
        status_bar_layout.addStretch()#添加一个可伸缩的区域，用于放置计算状态标签
        self.calc_status_label = QLabel("准备计算")
        self.calc_status_label.setStyleSheet("color: #ffffff; font-size: 14px; font-weight: bold;")
        self.calc_status_label.setAlignment(Qt.AlignVCenter | Qt.AlignRight)
        status_bar_layout.addWidget(self.calc_status_label)
        dashboard_layout.addWidget(status_bar_frame, stretch=0)

        # self.switch_display_page = SwitchDisplayPage(get_run_time_callback=self._get_input_time_value)
        # self.stacked_pages.addWidget(dashboard_page)
        # self.stacked_pages.addWidget(self.switch_display_page)
        # self.stacked_pages.setCurrentIndex(0)
        # self.input_widget.btn_confirm.clicked.connect(self.switch_display_page.refresh_by_input_time)
        # self.input_widget.in_time.editingFinished.connect(self.switch_display_page.refresh_by_input_time)
        # self.input_widget.btn_calculate.clicked.connect(self.switch_display_page.start_playback_by_input_time)
        main_layout.addWidget(dashboard_page, stretch=1)
        self.refresh_model_status()
        self._start_production_snapshot_watcher()

    # ==========================================
    # 业务逻辑与系统事件
    # ==========================================
    def _on_production_edit(self):
        """打开对话框编辑生产信息栏内容。"""
        dlg = ProductionEditDialog(self.info_widget.to_dict(), self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.info_widget.apply_from_dict(dlg.result_dict())
            self.info_widget.flash_action_message(
                "已更新生产信息（未写入快照时可点「保存快照」）", 4000
            )

    def _on_production_reload(self):
        """从 config.ini 与快照重新加载生产信息。"""
        self._reload_production_data()
        self.info_widget.flash_action_message("已从配置/快照重载生产信息", 4000)

    def _on_production_save_snapshot(self):
        """将当前生产信息写入 config 中指定的 JSON 文件。"""
        path = save_production_snapshot(self._app_config, self.info_widget.to_dict())
        self._production_snapshot_path = path
        self._production_snapshot_signature = self._get_snapshot_signature()
        self.info_widget.flash_action_message(f"已保存至: {path}", 5000)

    def _reload_production_data(self) -> None:
        """
        @description 重新读取配置和生产快照并刷新生产信息面板。
        @returns {None}
        """
        self._app_config = load_config_parser()
        self._production_snapshot_path = snapshot_path(self._app_config)
        data = load_production_data(self._app_config)
        self.info_widget.apply_from_dict(data)
        self._production_snapshot_signature = self._get_snapshot_signature()

    def _start_production_snapshot_watcher(self) -> None:
        """
        @description 启动快照监听定时器，检测到变更后自动刷新展示。
        @returns {None}
        """
        self._production_snapshot_timer = QTimer(self)
        self._production_snapshot_timer.timeout.connect(self._refresh_production_on_snapshot_change)
        self._production_snapshot_timer.start(1000)

    def _get_snapshot_signature(self):
        """
        @description 获取快照文件签名，用于识别内容更新。
        @returns {tuple | None} (mtime_ns, size) 或 None（文件不存在）
        """
        path = self._production_snapshot_path
        if not path or not path.exists():
            return None
        stat = path.stat()
        return stat.st_mtime_ns, stat.st_size

    def _refresh_production_on_snapshot_change(self) -> None:
        """
        @description 检测 production_snapshot 变更并自动刷新信息面板。
        @returns {None}
        """
        current_signature = self._get_snapshot_signature()
        if current_signature == self._production_snapshot_signature:
            return

        self._reload_production_data()
        self.info_widget.flash_action_message("检测到快照更新，已自动刷新", 2500)

    def reset_panel4_view(self):
        """重置区域4的3D视图"""
        if hasattr(self, 'vtk_single'):
            self.vtk_single.view_isometric()  # 切换回等轴视图
            self.vtk_single.reset_camera()  # 自动缩放以适应窗口
            self.vtk_single.render()  # 强制刷新界面

    def on_refresh_realtime_clicked(self):
        """区域 3：按当前时间与刷新间隔立即重播，不重置视角与标量滑条。"""
        total_s = self.input_widget.get_total_time_seconds()
        refresh_s = self.input_widget.get_refresh_interval_seconds()
        if not self._panel3.refresh_playback(total_s, refresh_s):
            self.calc_status_label.setText("请先完成计算")

    def on_calculate_clicked(self):
        """执行拟合计算并刷新区域 8 的 VTK 结果。"""
        self.calc_status_label.setText("计算中")
        QApplication.processEvents()

        calc_time = self.input_widget.in_time.text().strip()
        self.info_widget.lbl_time_info.setText(f"{calc_time} s")

        try:
            result_dir = run_calculation(self)
            total_s = self.input_widget.get_total_time_seconds()
            refresh_s = self.input_widget.get_refresh_interval_seconds()
            self._panel3.load_calculation_result(result_dir, total_s, refresh_s)
            self.final_result_widget.load_vtk_file(result_dir)
            self.calc_status_label.setText("计算完成")
        except Exception as exc:
            print(f"计算失败: {exc}")
            self.calc_status_label.setText("计算失败")

    def update_time(self):
        self.time_label.setText(QDateTime.currentDateTime().toString("yyyy-MM-dd  HH:mm:ss"))

    def refresh_model_status(self):
        """
        @description 刷新底部状态栏中的模型文件检查结果。
        @returns {None}
        """
        model_dir = self.load_model_dir()
        _ , model_count = check_model_files(model_dir=model_dir, expected_count=9)
        self.status_bar_label.setText(f"模型数量为 {model_count}")

    def load_model_dir(self) -> Path:
        """
        @description 解析模型目录，优先主程序入口目录，失败后回退到 path_config.ini。
        @returns {Path} 模型数据目录路径。
        """
        entry_dir = Path(sys.argv[0]).resolve().parent
        primary_dir = entry_dir / "models" / "data_models"
        if primary_dir.exists():
            return primary_dir

        config_paths = [
            entry_dir / "path_config.ini",
            Path(__file__).resolve().parent / "path_config.ini",
        ]

        config = configparser.ConfigParser()
        for config_path in config_paths:
            if not config_path.exists():
                continue
            config.read(config_path, encoding="utf-8")
            if config.has_section("models_path") and config.has_option("models_path", "models_path"):
                base_model_path = config.get("models_path", "models_path", fallback="").strip()
                if base_model_path:
                    return Path(base_model_path) / "data_models"

        return primary_dir

    def closeEvent(self, event):
        if hasattr(self, "_panel3"):
            self._panel3.close_vtk()
        if hasattr(self, "vtk_single"):
            self.vtk_single.close()
        # 2. 处理已封装出去的 vtk 组件 (区域 8)
        if hasattr(self, 'final_result_widget'):
            self.final_result_widget.close_vtk()
        event.accept()

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
            self.btn_fullscreen.setText("⛶")
        else:
            self.showFullScreen()
            self.btn_fullscreen.setText("🗗")

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_F11, Qt.Key_Escape):
            if self.isFullScreen():
                self.showNormal()
                self.btn_fullscreen.setText("⛶")
            elif event.key() == Qt.Key_F11:
                self.showFullScreen()
                self.btn_fullscreen.setText("🗗")

    # def toggle_page(self):
    #     """
    #     @description 在主页面与切换页面之间切换。
    #     @returns {None}
    #     """
    #     current_index = self.stacked_pages.currentIndex()
    #     next_index = 1 if current_index == 0 else 0
    #     self.stacked_pages.setCurrentIndex(next_index)
    #     self.btn_switch_page.setText("返回主页" if next_index == 1 else "切换页面")

    # def _get_input_time_value(self):
    #     """
    #     /**
    #      * @description 获取面板 6 中的时间输入文本
    #      * @returns {str} 时间输入值
    #      */
    #     """
    #     return self.input_widget.in_time.text().strip()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = IndustrialDashboard()
    # window.showFullScreen()
    window.showNormal()#全屏切换
    window.btn_fullscreen.setText("⛶")
    sys.exit(app.exec())