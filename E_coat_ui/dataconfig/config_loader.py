# dataconfig/config_loader.py
"""
从 config.ini 与可选 JSON 快照加载应用配置。
"""
from __future__ import annotations

import configparser
import json
from pathlib import Path
from typing import Any, Dict, Tuple

PRODUCTION_KEYS: Tuple[str, ...] = (
    "bath_info",
    "mat_info",
    "cur_info",
    "time_info",
    "done",
    "pending",
    "abnormal",
    "run_status",
)


def dataconfig_dir() -> Path:
    """返回 dataconfig 目录（与本模块同级）。"""
    return Path(__file__).resolve().parent


def load_config_parser() -> configparser.ConfigParser:
    """读取 config.ini，不存在节时返回空节由调用方处理。"""
    cfg = configparser.ConfigParser(interpolation=None)
    path = dataconfig_dir() / "config.ini"
    read = cfg.read(path, encoding="utf-8")
    if not read:
        raise FileNotFoundError(f"未找到配置文件: {path}")
    return cfg


def get_input_defaults(cfg: configparser.ConfigParser) -> Dict[str, str]:
    """
    @param cfg: 已加载的 ConfigParser
    @returns 数据输入区默认值：time, current, bath, material
    """
    if not cfg.has_section("input_defaults"):
        return {"time": "120", "current": "15.5", "bath": "GLB-01", "material": "MAT-2024"}
    sec = cfg["input_defaults"]
    return {
        "time": sec.get("time", "120").strip(),
        "current": sec.get("current", "15.5").strip(),
        "bath": sec.get("bath", "GLB-01").strip(),
        "material": sec.get("material", "MAT-2024").strip(),
    }


def _fallback_production_display(cfg: configparser.ConfigParser) -> Dict[str, str]:
    defaults: Dict[str, str] = {
        "bath_info": "正常 (pH 4.5)",
        "mat_info": "MAT-2024",
        "cur_info": "15.5 A",
        "time_info": "45 s",
        "done": "1,240 件",
        "pending": "12 件",
        "abnormal": "0 件",
        "run_status": "当前设备状态: 正常运行",
    }
    if not cfg.has_section("production_display"):
        return defaults
    sec = cfg["production_display"]
    out = dict(defaults)
    for k in PRODUCTION_KEYS:
        # SectionProxy 无 has_option，使用 ConfigParser 或 `k in sec`
        if cfg.has_option("production_display", k):
            out[k] = sec.get(k, fallback=defaults[k]).strip()
    return out


def get_production_source(cfg: configparser.ConfigParser) -> str:
    """@returns ini | file（小写）"""
    if not cfg.has_section("production"):
        return "file"
    return cfg.get("production", "source", fallback="file").strip().lower()


def snapshot_path(cfg: configparser.ConfigParser) -> Path:
    """JSON 快照文件绝对路径。"""
    name = "production_snapshot.json"
    if cfg.has_section("production"):
        name = cfg.get("production", "snapshot_file", fallback=name).strip() or name
    return dataconfig_dir() / name


def load_production_data(cfg: configparser.ConfigParser) -> Dict[str, str]:
    """
    按 [production] source 从 ini 或 JSON 合并加载生产信息展示数据。

    @param cfg: 已加载的 ConfigParser
    @returns PRODUCTION_KEYS 对应的字符串字典
    """
    fallbacks = _fallback_production_display(cfg)
    source = get_production_source(cfg)
    if source == "ini":
        return {k: fallbacks[k] for k in PRODUCTION_KEYS}

    path = snapshot_path(cfg)
    if path.is_file():
        with open(path, encoding="utf-8") as f:
            raw: Any = json.load(f)
        if not isinstance(raw, dict):
            return {k: fallbacks[k] for k in PRODUCTION_KEYS}
        out: Dict[str, str] = {}
        for k in PRODUCTION_KEYS:
            v = raw.get(k, fallbacks[k])
            out[k] = str(v).strip() if v is not None else fallbacks[k]
        return out

    return {k: fallbacks[k] for k in PRODUCTION_KEYS}


def save_production_snapshot(cfg: configparser.ConfigParser, data: Dict[str, str]) -> Path:
    """
    将当前生产信息写入 config 指定的 JSON 文件。

    @param data: 须包含 PRODUCTION_KEYS
    @returns 写入的文件路径
    """
    path = snapshot_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {k: data.get(k, "") for k in PRODUCTION_KEYS}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path
