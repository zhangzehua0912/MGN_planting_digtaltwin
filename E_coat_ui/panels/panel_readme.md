*_7_panel_info*

数据究竟从哪来：load_production_data
逻辑在 dataconfig/config_loader.py：

先根据 config.ini 得到一套兜底文案：[production_display]（缺省则用代码里的默认字符串）。
读 [production] → source（默认是 "file"）：
source == "ini"：展示数据直接来自 config.ini 的 [production_display]（及内置默认合并结果）。
否则（file，默认）：去读 JSON 快照（默认文件名 production_snapshot.json，路径在 dataconfig 下，也可在 ini 里用 snapshot_file 改名）。
若 JSON 存在且为对象：各键用 JSON 里的值，缺的用上面的兜底。
若 JSON 不存在或内容不是 dict：退回 与 ini 分支相同的那套 [production_display] 兜底。

- `config.ini` **一定会被读**：用来决定 `source`、快照文件名，以及**无快照/用** `ini` **模式时的展示内容**（`[production_display]`）。
- `production_snapshot.json`**（或可配置名的 JSON）**：仅在 `source` **为** `file`**（默认）且文件存在** 时作为**主要展示数据源**；否则仍用 ini 里的 `production_display` 兜底。

「重载数据」按钮也是再次调用 `load_production_data`，逻辑与启动时一致（见 `main_ui.py` 里 `_on_production_reload` 的注释「从 config.ini 与快照重新加载」）。