import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree


def find_xpl_files(directory):
    """
    在指定目录下查找所有 .xpl 文件（不搜索子文件夹）。
    """
    dir_path = Path(directory)
    return [str(file) for file in dir_path.iterdir()
            if file.is_file() and file.suffix.lower() == '.xpl']


def read_part_names(xpl_file):
    """
    读取单个 .xpl 文件中的所有 partName（zone 名称）。
    """
    part_names = []
    with open(xpl_file, 'r') as file:
        # Step 1: 跳过文件头并读取区块总数等基础元信息。
        next(file)

        # 标量名仅用于对齐读取流程，当前逻辑不参与后续计算。
        scalar_label = file.readline().strip()[:-1].split(":")

        # Step 2: 读取 zone 总数，按 zone 逐块解析。
        zone_count = int(file.readline().strip())

        for _ in range(zone_count):
            # Step 3: 读取当前 zone 的描述字段，并提取 partName。
            partName = file.readline().strip()
            part_names.append(partName)      # 只保留 partName

            groupName = file.readline().strip()
            bodyName = file.readline().strip()
            domainName = file.readline().strip()
            valueFlag = file.readline().strip()

            # Step 4: 跳过顶点数据区（坐标和数值行）。
            verticeNum = int(file.readline().strip())
            for _ in range(verticeNum):
                file.readline()  # 跳过坐标+数值行

            # Step 5: 跳过单元拓扑区，定位到下一个 zone。
            cellNum = int(file.readline().strip())
            for _ in range(cellNum):
                file.readline()  # 跳过单元拓扑行
    return part_names


def _parse_xpl_sections(file_path: str, part_names: list) -> tuple[dict[str, pd.DataFrame], list]:
    """
    将单个 .xpl 解析为「section 名称 -> 顶点 DataFrame」。

    @param file_path: .xpl 路径
    @param part_names: 参与匹配的 zone 名称列表（与 read_part_names 一致）
    @returns: (section_dfs, file_structure) — file_structure 为按行记录的原始文本
    """
    section_dfs: dict[str, pd.DataFrame] = {}
    file_structure: list = []

    with open(file_path, 'r', encoding='utf-8') as file:
        lines = file.readlines()

    current_section = None
    data_started = False
    data_list = []
    skip_line = 0
    expected_sections = 0
    section_count = 0
    num_col = 4

    for i, raw in enumerate(lines):
        line = raw.strip()
        file_structure.append(line)
        if i == 1:
            num_col = len(line.split(":")) - 1
        if i == 2:
            try:
                expected_sections = int(line)
            except ValueError:
                print(f"警告：无法解析 `{file_path}` 中的 section 数量，默认 1")

        if line in part_names:
            if section_count >= expected_sections:
                break
            if current_section and data_list:
                section_dfs[current_section] = pd.DataFrame(
                    data_list, columns=['X', 'Y', 'Z', 'Thickness']
                )
                data_list = []

            current_section = line
            data_started = True
            skip_line = 4

        elif data_started and skip_line > 0:
            skip_line -= 1

        elif data_started and skip_line == 0:
            values = line.split()
            if len(values) >= num_col:
                x, y, z, thickness = map(float, values[:4])
                data_list.append([x, y, z, thickness])

    if current_section and data_list:
        section_dfs[current_section] = pd.DataFrame(
            data_list, columns=['X', 'Y', 'Z', 'Thickness']
        )

    return section_dfs, file_structure


def _thickness_align_nearest_xyz(
    ref_xyz: np.ndarray,
    src_xyz: np.ndarray,
    src_thickness: np.ndarray,
    ) -> np.ndarray:
    """
    对每个参考点，在源点云中取欧氏距离最近顶点的厚度（距离为 0 即为精确 `(X,Y,Z)` 对齐）。

    @param ref_xyz: 基准坐标，形状 (n, 3)
    @param src_xyz: 待对齐文件坐标，形状 (m, 3)；多余点不参与输出，仅作最近邻查询
    @param src_thickness: 与 src_xyz 行对齐的厚度，形状 (m,)
    @returns: 与 ref_xyz 行对齐的厚度，形状 (n,)
    """
    if ref_xyz.size == 0:
        return np.array([], dtype=np.float64)
    if src_xyz.shape[0] == 0:
        return np.full(ref_xyz.shape[0], np.nan, dtype=np.float64)
    tree = cKDTree(src_xyz)
    _, idx = tree.query(ref_xyz, k=1)
    return src_thickness[idx]


def Getdf(filepath: list[str], part_names: list, reference_index: int = 0):
    """
    解析多个 .xpl：以 `filepath[reference_index]` 的 `(X,Y,Z)` 为唯一网格；
    其余文件按最近邻将厚度映射到该网格。

    @returns: (section_data, file_structure)
    """
    if not filepath:
        return {}, []

    if reference_index < 0 or reference_index >= len(filepath):
        raise IndexError("reference_index 超出 filepath 范围")

    file_names = [Path(fp).stem for fp in filepath]
    parsed: list[dict[str, pd.DataFrame]] = []
    ref_structure: list = []

    for j, fp in enumerate(filepath):
        sec_map, file_structure = _parse_xpl_sections(fp, part_names)
        parsed.append(sec_map)
        if j == reference_index:
            ref_structure = file_structure

    ref_map = parsed[reference_index]
    section_data: dict[str, pd.DataFrame] = {}

    for section_name, ref_df in ref_map.items():
        base = ref_df[['X', 'Y', 'Z']].copy()
        ref_xyz = base.to_numpy(dtype=np.float64)

        base[file_names[reference_index]] = ref_df['Thickness'].to_numpy(dtype=np.float64)

        for j, fp in enumerate(filepath):
            if j == reference_index:
                continue
            col = file_names[j]
            if section_name not in parsed[j]:
                base[col] = np.nan
                print(f"警告：`{fp}` 中无 section `{section_name}`，列 `{col}` 置为 NaN")
                continue
            cand = parsed[j][section_name]
            src_xyz = cand[['X', 'Y', 'Z']].to_numpy(dtype=np.float64)
            src_t = cand['Thickness'].to_numpy(dtype=np.float64)
            base[col] = _thickness_align_nearest_xyz(ref_xyz, src_xyz, src_t)

        section_data[section_name] = base

    return section_data, ref_structure





if __name__ == '__main__':
    folder_paths = Path(__file__).parent / 'ecoating_xpls' / '1'
    paths = find_xpl_files(folder_paths)
    part_names = read_part_names(paths[0])
    data, structure = Getdf(paths, part_names)

