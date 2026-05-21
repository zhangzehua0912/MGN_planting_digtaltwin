#生成file_structure用于写入计算的数据
'''
这段代码的作用：
根据模板文件内容 (file_structure) 和拟合出来的厚度结果 (fitted_results)，
按 new_x 里不同的取值，生成一批新的 .xpl 文件，每个文件里把对应 section 的“第4列数值(厚度)”替换成拟合出来的值，
然后写到 output_dir。
'''
from pathlib import Path
import numpy as np


def _xpl_filename_from_prediction(new_x_values) -> str:
    """
    @description 由预测工艺点生成 ``时间_电流.xpl`` 文件名。
    @param new_x_values: 单点，如 ``[t_min, current]`` 或嵌套列表
    @returns {str}
    """
    arr = np.asarray(new_x_values, dtype=float).ravel()
    if arr.size < 2:
        raise ValueError(f"预测点需包含时间与电流两项: {new_x_values}")
    t_val, c_val = float(arr[0]), float(arr[1])

    def _fmt(v: float) -> str:
        return str(int(v)) if v == int(v) else str(v)

    return f"{_fmt(t_val)}_{_fmt(c_val)}.xpl"


def generate_xpl_files(fitted_results, file_structure, new_x, output_dir, part_names):
    """
    @description 按预测工艺点生成 xpl，文件名为 ``时间_电流.xpl``。
    """
    points = new_x
    if points and not isinstance(points[0], (list, tuple, np.ndarray)):
        points = [points]

    for idx, new_x_values in enumerate(points):
        new_file_structure = []
        current_section = None
        section_index = 0  # 记录当前 section 数据行数
        skip_next_lines = 0  # 控制遇到新 section 后跳过的行数

        for line in file_structure:
            if line in part_names:  # 识别 section
                current_section = line
                section_index = 0  # 重新计数
                skip_next_lines = 4  # **锁定接下来 4 行不修改**
                new_file_structure.append(line)

            elif skip_next_lines > 0:  # **跳过新 section 后的 4 行**
                new_file_structure.append(line)
                skip_next_lines -= 1  # 递减计数，确保前 4 行不变

            else:
                values = line.split()
                if len(values) >= 4 and current_section in fitted_results:
                    try:
                        # 获取当前 section 对应的 T-fit 结果
                        fitted_data = fitted_results[current_section]
                        new_thickness = fitted_data.iloc[section_index].iloc[-1][idx]  # 选择正确的新厚度
                        values[3] = f"{new_thickness:.6f}"  # 替换第四列（厚度）
                        new_file_structure.append("\t".join(values))
                        section_index += 1
                    except (KeyError, IndexError):
                        new_file_structure.append(line)  # 若发生错误，保持原数据
                else:
                    new_file_structure.append(line)  # 直接保留未解析的行

        # 生成新的文件名
        new_file_structure.append("")
        new_filename = Path(output_dir) / _xpl_filename_from_prediction(new_x_values)
        with open(new_filename, 'w', encoding='utf-8') as output_file:
            output_file.write("\n".join(new_file_structure))

        print(f"Generated: {new_filename}")



