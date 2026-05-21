
from feather_save import (
    save_df_cookies,
    backup_feather,
    save_section_data,
    save_structure_pkl,
    load_section_data,
    read_structure_pkl,
    list_part_names_from_cache,
)
from _fit_result import fit_result
from generate_xpl_structure import generate_xpl_files
from clean_xpl import Getdf, read_part_names
import sys,shutil
from datetime import datetime
from pathlib import Path
import pandas as pd


def load_path():
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    else:
        current_dir = Path(__file__).parent
        return current_dir



def prepare_xpl_output_dir(output_dir: Path | None = None):
    """
    @description 备份输出目录中已有 xpl，再写入新结果。
    @param output_dir: 目标目录，默认 sim_Agent/temp/result
    """
    output_dir = Path(output_dir or (load_path() / r'temp\result'))
    output_dir.mkdir(parents=True, exist_ok=True)

    # 找出当前目录下所有 .xpl 文件
    xpl_files = list(output_dir.glob("*.xpl"))
    if not xpl_files:
        return output_dir  # 没有旧文件，直接用原目录
    # 生成时间戳目录名，例如 backup_20251212_153045
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = output_dir / f"backup_{timestamp}"
    backup_dir.mkdir()

    # 把现有的 xpl 文件全部移动到备份目录
    for f in xpl_files:
        shutil.move(str(f), str(backup_dir / f.name))
    return backup_dir




def save_clean_xpl_result(data: dict[str, pd.DataFrame], structure: list, cache_dir: Path | None = None):
    backup_feather(cache_dir)
    save_section_data(data, cache_dir, backup=False)
    save_structure_pkl(structure, cache_dir)


def load_clean_xpl_result(cache_dir: Path | None = None) -> tuple[dict[str, pd.DataFrame], list | None]:
    data = load_section_data(cache_dir)
    structure = read_structure_pkl(cache_dir)
    return data, structure


def _resolve_part_names(xpl_list=None, cache_dir: Path | None = None) -> list:
    """
    解析 zone 名称列表：有 xpl 时从列表首个文件读取，否则从 temp/cache 下 .feather 文件名读取。

    @param xpl_list: .xpl 路径列表，可为 None
    @param cache_dir: feather 缓存目录，默认 get_cache_dir()
    """
    if xpl_list:
        first = Path(xpl_list[0])
        if first.suffix.lower() != '.xpl':
            raise TypeError("确保都是xpl格式")
        return read_part_names(str(first))
    part_names = list_part_names_from_cache(cache_dir)
    if not part_names:
        raise ValueError(f"无法获取 partname：{cache_dir} 中无 .feather 文件")
    return part_names


def _caculate_main(
    xpl_list,
    params=None,
    newx=None,
    n_fit=1,
    smooth_k=8,
    ridge_alpha=1e-6,
    cache_dir: Path | None = None,
    result_dir: Path | None = None,
):
    """
    @description 解析 xpl 或读缓存，拟合工艺参数并生成预测 xpl。
    @param xpl_list: xpl 路径列表；缓存可用时传 None
    @param params: 训练因子 ``[[时间 min...], [电流 A...]]``
    @param newx: 预测点，如 ``[[t_min, current]]``
    @param cache_dir: feather/pkl 缓存目录
    @param result_dir: 生成 xpl 的输出目录
    @returns {Path} result_dir
    """
    result_dir = Path(result_dir or (load_path() / r'temp\result'))
    result_dir.mkdir(parents=True, exist_ok=True)

    result = None
    structure = None
    partname = None

    if xpl_list:
        if not hasattr(xpl_list, "__iter__"):
            raise TypeError("确保是可迭代对象")
        xpl_paths = [str(Path(p)) for p in xpl_list]
        if not all(p.lower().endswith('.xpl') for p in xpl_paths):
            raise TypeError("确保都是xpl格式")
        partname = _resolve_part_names(xpl_paths, cache_dir=cache_dir)
        result, structure = Getdf(xpl_paths, partname)
        save_clean_xpl_result(result, structure, cache_dir=cache_dir)
    else:
        partname = _resolve_part_names(cache_dir=cache_dir)
        result, structure = load_clean_xpl_result(cache_dir=cache_dir)
        if not result:
            raise ValueError("缓存为空，请提供 xpl_list 或先运行解析保存缓存")

    if params is not None and newx is not None:
        fitted_results, newx = fit_result(
            result, params, newx,
            n_fit=n_fit,
            smooth_k=smooth_k,
            ridge_alpha=ridge_alpha,
        )

        prepare_xpl_output_dir(result_dir)
        generate_xpl_files(fitted_results, structure, newx, result_dir, partname)
    else:
        raise TypeError("无输入值")

    return result_dir




if __name__=='__main__':
    # list=[r'C:\Users\ZZH\Desktop\涂装ai_预测\data\宏观\test\11out.xpl',r'C:\Users\ZZH\Desktop\涂装ai_预测\data\宏观\test\12out.xpl',r'C:\Users\ZZH\Desktop\涂装ai_预测\data\宏观\test\13out.xpl']
    # path=fr'C:\Users\lenovo\PyCharmMiscProject\pythonProject\MGN_planting_digtaltwin\sim_Agent\ecoating_xpls\1'
    # path_list=find_xpl_files(path)
    # print(_caculate_main(None, [[180,180,180],[250, 305, 360]], [[180,270]]))
    # prepare_xpl_output_dir()
    print(load_path())



