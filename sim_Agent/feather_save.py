from pathlib import Path
import pickle
import pandas as pd
from datetime import datetime
import shutil


def backup_feather(path):
    FeatherFiles = list(Path(path).glob('*.feather'))  # 列出了path路径文件夹下方的所有feather文件
    if FeatherFiles:  # 备份文件用
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        new_folder = path / f"feather_backup_{timestamp}"
        new_folder.mkdir(exist_ok=True, parents=True)
        for file in FeatherFiles:
            try:
                dest = new_folder / file.name
                shutil.move(str(file), str(dest))  # 需要转换为字符串兼容旧版Python
                print(f"已备份: {file.name} -> {dest}")
            except Exception as e:
                print(f"备份失败 {file.name}: {str(e)}")

def save_df_cookies(df,path,name):
    if path.is_dir():#做一个文件类型的判断
        filename=name+'.feather'
        df.to_feather(Path(path)/filename)
    else:
        print("文件夹地址错误")

# 读取
def read_df_cookies(filename):
    path = Path(filename)
    if path.is_file():
        return pd.read_feather(path)
    else:
        print("文件地址错误")


def save_structure_pkl(structure, path, name='structure'):
    """
    将 xpl 行结构列表保存为 pkl 文件。

    @param structure: 按行记录的原始文本列表
    @param path: 目标目录（Path 或 str）
    @param name: 文件名（不含扩展名），默认 structure
    """
    path = Path(path)
    if not path.is_dir():
        print("文件夹地址错误")
        return
    pkl_path = path / f"{name}.pkl"
    with open(pkl_path, 'wb') as f:
        pickle.dump(structure, f)


def read_structure_pkl(filename):
    """
    从 pkl 文件读取 xpl 行结构列表。

    @param filename: pkl 文件路径，或含 structure.pkl 的目录
    @returns: structure 列表；文件不存在时返回 None
    """
    path = Path(filename)
    if path.is_dir():
        path = path / 'structure.pkl'
    if not path.is_file():
        print("文件地址错误")
        return None
    with open(path, 'rb') as f:
        return pickle.load(f)


def save_section_data(section_data, path, backup=True):
    """
    将 section_data（section 名 -> DataFrame）逐 section 保存为 feather。

    @param section_data: Getdf 返回的 data 字典
    @param path: 保存目录
    @param backup: 保存前是否调用 backup_feather 备份已有 feather
    """
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    if backup:
        backup_feather(path)
    for section, df in section_data.items():
        save_df_cookies(df, path, section)


def list_part_names_from_cache(path):
    """
    从缓存目录列出所有 .feather 文件名（不含扩展名）作为 section / part 名。

    @param path: 缓存目录，如 temp/cache
    @returns: 按文件名排序的 section 名列表
    """
    path = Path(path)
    if not path.is_dir():
        return []
    return [f.stem for f in sorted(path.glob('*.feather'))]


def load_section_data(path):
    """
    从目录读取所有 section 的 feather，还原为 section_data 字典。

    @param path: 含 *.feather 的目录（不含 feather_backup_* 子目录中的文件）
    @returns: dict[str, pd.DataFrame]
    """
    path = Path(path)
    section_data = {}
    for section in list_part_names_from_cache(path):
        feather_file = path / f'{section}.feather'
        df = read_df_cookies(feather_file)
        if df is not None:
            section_data[section] = df
    return section_data


if __name__ == '__main__':
    print(read_df_cookies(rf'C:\Users\lenovo\PyCharmMiscProject\pythonProject\MGN_planting_digtaltwin\sim_Agent\temp\1\900fit.feather'))