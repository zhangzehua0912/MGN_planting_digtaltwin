"""
UI 计算入口：解析 data_models 零件目录、调用 sim_Agent.caculate_main，并刷新结果 VTK。
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from main_ui import IndustrialDashboard

_E_COAT_ROOT = Path(__file__).resolve().parents[1]
_PROJECT_ROOT = _E_COAT_ROOT.parent
_SIM_AGENT_DIR = _PROJECT_ROOT / "sim_Agent"
# 追加到 path 末尾，避免覆盖 E_coat_ui 的 function 包（否则 XPL2vtk 会误用 sim_Agent 里依赖 magic 的版本）
if str(_SIM_AGENT_DIR) not in sys.path:
    sys.path.append(str(_SIM_AGENT_DIR))

from clean_xpl import find_xpl_files  # noqa: E402
from caculate_main import _caculate_main  # noqa: E402


def parse_xpl_stem(stem: str) -> tuple[float, float]:
    """
    @description 从 ``时间_电流`` 形式的文件名解析工艺参数。
    @param stem: 不含扩展名的文件名
    @returns {tuple[float, float]} (时间 min, 电流 A)
    """
    parts = stem.split("_")
    if len(parts) < 2:
        raise ValueError(f"xpl 文件名不符合「时间_电流」规范: {stem}")
    return float(parts[0]), float(parts[1])


def resolve_part_data_dir(model_dir: Path, folder_name: str) -> Path:
    """
    @description 根据面板 4 选中的零件名定位 data_models 子目录。
    @param model_dir: data_models 根目录
    @param folder_name: 当前选中零件文件夹名
    @returns {Path}
    """
    part_dir = model_dir / folder_name
    if not part_dir.is_dir():
        raise FileNotFoundError(f"未找到零件数据目录: {part_dir}")
    return part_dir


def collect_params_from_xpl_dir(part_dir: Path) -> tuple[list[str], list[float], list[float]]:
    """
    @description 扫描零件目录下 xpl，提取训练用时间与电流列表。
    @param part_dir: 零件数据目录
    @returns {tuple} (xpl 路径列表, 时间列表, 电流列表)
    """
    xpl_paths = find_xpl_files(str(part_dir))
    if not xpl_paths:
        raise FileNotFoundError(f"目录中无 .xpl 文件: {part_dir}")

    times: list[float] = []
    currents: list[float] = []
    for path in sorted(xpl_paths, key=lambda p: Path(p).name.lower()):
        stem = Path(path).stem
        t_min, cur = parse_xpl_stem(stem)
        times.append(t_min)
        currents.append(cur)
    return xpl_paths, times, currents


def cache_is_ready(cache_dir: Path) -> bool:
    """
    @description 判断 cache 是否已有 feather 与 structure.pkl，可跳过 xpl 解析。
    @param cache_dir: 缓存目录
    @returns {bool}
    """
    cache_dir = Path(cache_dir)
    if not cache_dir.is_dir():
        return False
    has_feather = any(cache_dir.glob("*.feather"))
    has_pkl = (cache_dir / "structure.pkl").is_file()
    return has_feather and has_pkl


def build_newx_from_input(time_seconds: str, current_amp: str) -> list[list[float]]:
    """
    @description 从面板 6 输入构造预测工艺点（时间 min、电流 A）。
    @param time_seconds: 时间字符串，单位秒
    @param current_amp: 电流字符串，单位 A
    @returns {list[list[float]]} 形如 ``[[t_min, current]]``
    """
    t_min = float(time_seconds.strip()) / 60.0
    current = float(current_amp.strip())
    return [[t_min, current]]


def run_calculation(dashboard: "IndustrialDashboard") -> Path:
    """
    @description 执行一次完整计算：解析/拟合/生成 xpl，并返回 result 目录供 VTK 加载。
    @param dashboard: 主窗口实例
    @returns {Path} 生成的 xpl 所在 result 目录
    """
    folder_name = dashboard._panel4.folder_combo.currentText().strip()
    if not folder_name:
        raise ValueError("请先在「当前零部件」面板选择零件")

    model_dir = dashboard.load_model_dir()
    part_dir = resolve_part_data_dir(model_dir, folder_name)
    cache_dir = part_dir / "cache"
    result_dir = part_dir / "result"
    cache_dir.mkdir(parents=True, exist_ok=True)
    result_dir.mkdir(parents=True, exist_ok=True)

    xpl_paths, times, currents = collect_params_from_xpl_dir(part_dir)
    params = [times, currents]

    time_s = dashboard.input_widget.in_time.text()
    current_a = dashboard.input_widget.in_current.text()
    newx = build_newx_from_input(time_s, current_a)

    use_cache = cache_is_ready(cache_dir)
    xpl_arg = None if use_cache else xpl_paths

    out_dir = _caculate_main(
        xpl_arg,
        params,
        newx,
        cache_dir=cache_dir,
        result_dir=result_dir,
    )
    return Path(out_dir)
