import os
import sys

# 获取当前虚拟环境中的 PySide6 目录
pyside_path = os.path.join(os.path.dirname(sys.executable), "Lib", "site-packages", "PySide6")
if os.path.exists(pyside_path):
    os.add_dll_directory(pyside_path) # 强行把这个目录加到 DLL 搜索最前面
from PySide6.QtWidgets import QApplication, QDialog, QMainWindow, QWidget
# 后续代码...
