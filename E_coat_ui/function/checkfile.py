from pathlib import Path


def check_model_files(model_dir: str | Path, expected_count: int = 2) -> tuple[bool, int]:
    """
    @description 校验 ``model_dir`` 下有多少个子目录名称以 ``part`` 开头（不区分大小写），并与期望数量比较。
    @param model_dir - 模型根目录（一般为 ``data_models``）
    @param expected_count - 期望的以 part 开头的文件夹个数
    @returns {(bool, int)} 是否达到期望数量、实际统计到的文件夹个数
    """
    path_obj = Path(model_dir)
    if not path_obj.exists() or not path_obj.is_dir():
        return False, 0

    prefix = "part"
    matched_count = sum(
        1
        for item in path_obj.iterdir()
        if item.is_dir() and item.name.lower().startswith(prefix)
    )
    return matched_count == expected_count, matched_count
