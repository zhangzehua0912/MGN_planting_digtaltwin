# xpl to vtk
from pathlib import Path

import numpy as np
import pyvista as pv
import struct


def _vtk_output_filename(xpl_stem: str, izone: int, zone_count: int) -> str:
    """
    @description VTK 文件名与 XPL 主文件名一致（仅改后缀为 .vtk）；多区域时在扩展名前加 _{{izone}} 以免覆盖。
    @param xpl_stem - XPL 文件名不含扩展名
    @param izone - 当前区域索引
    @param zone_count - 区域总数
    @returns {str} 带 .vtk 后缀的文件名（不含目录）
    """
    if zone_count <= 1:
        return f"{xpl_stem}.vtk"
    return f"{xpl_stem}_{izone}.vtk"


def read_XPL_type(xpl_filename, vtk_filename):
    """
    @description 根据文件头前 4 字节识别 XPL 类型并转换，不依赖 MIME / magic。
    @param xpl_filename - XPL 源文件路径
    @param vtk_filename - VTK 输出目录路径
    """
    path = Path(xpl_filename)
    if not path.is_file():
        print(f"文件不存在: {path}")
        return
    with path.open("rb") as f:
        header4 = f.read(4)
    if len(header4) < 4:
        print("不能识别此文件（文件过短），请确认后打开!")
        return
    xpl_stem = path.stem
    if header4 == b"#xpl":
        read_XPL_ASCII(path, vtk_filename, xpl_stem)
        return
    if header4 == b"$XPL":
        read_XPL_Binary(path, vtk_filename, xpl_stem)
        return
    if header4 == b"$CR$":
        print("打开的XPL文件是加密的，请解密后使用!")
        return
    print("不能识别此文件，请确认后打开!")

# 读取文本型XPL文件
def read_XPL_ASCII(xpl_file, vtk_file, xpl_stem: str):
    with open(xpl_file, 'r') as file:
        # 丢掉首行文件头
        next(file)
        # 读取标量名
        scalar_label = file.readline().strip()[:-1].split(":")#读取第二行
        label_count = len(scalar_label)#计算标量的数量
        zone_count = file.readline().strip()#读取区域数量
        zone_count = int(zone_count)

        for izone in range(0, zone_count):
            # 初始化记录值
            vertices = []
            values = []
            cells = []
            partName = file.readline().strip()
            groupName = file.readline().strip()
            bodyName = file.readline().strip()
            domainName = file.readline().strip()
            valueFlag = file.readline().strip()
            verticeNum = int(file.readline().strip())#读取该区域的顶点数量

            for ivex in range(0, verticeNum):
                line = file.readline().strip()
                parts = line.split()
                x, y, z = map(float, parts[:3])
                vertex = (x, y, z)
                vertices.append(vertex)
                value = list(map(float, parts[3:]))
                values.append(value)

            cellNum = int(file.readline().strip())#读取单元格数量

            for icell in range(0, cellNum):
                line = file.readline().strip()
                parts = line.split()
                cells.append(len(parts))
                for idx in range(0, len(parts)):
                    cells.append(int(parts[idx]))

            value_arr = np.array(values, dtype=np.float64)

            mesh = pv.PolyData(vertices, cells)

            for idx in range(0, len(scalar_label)):
                mesh.point_data[scalar_label[idx]] = value_arr[:, idx]

            #
            mesh.save(f'{vtk_file}/{partName}_{izone}.vtk', binary=False)

    print(f'{xpl_file}转换为VTK格式正常结束！')


# 读取二进制型XPL文件
def read_XPL_Binary(xpl_file, vtk_file):
    with open(xpl_file, 'rb') as file:
        # tmp = struct.unpack('<I', file.read(4))
        # text = file.read(4).decode('ascii')
        # 丢掉前8字节，文件头和版本号
        file.read(8)
        tmp_num = struct.unpack('<I', file.read(4))[0]
        scalar_label = file.read(tmp_num).decode('ascii')
        scalar_label = scalar_label[:-1].split(":")
        label_count = len(scalar_label)
        zone_count = struct.unpack('<I', file.read(4))[0]
        #
        for izone in range(0, zone_count):
            tmp_num = struct.unpack('<I', file.read(4))[0]
            partName = file.read(tmp_num).decode('ascii')
            partName = partName[:-1]
            tmp_num = struct.unpack('<I', file.read(4))[0]
            groupName = file.read(tmp_num).decode('ascii')
            tmp_num = struct.unpack('<I', file.read(4))[0]
            bodyName = file.read(tmp_num).decode('ascii')
            tmp_num = struct.unpack('<I', file.read(4))[0]
            domainName = file.read(tmp_num).decode('ascii')
            # 丢弃flag，4个为一标量值
            file.read(4 * label_count)

            # 开始处理结构数据
            vertices = []
            values = []
            cells = []

            # 处理节点数据块 标量个数+3个坐标，乘4位，乘节点个数
            tmp_num = struct.unpack('<I', file.read(4))[0]

            block_data = file.read((label_count + 3) * 4 * tmp_num)
            tmp_numpy = np.frombuffer(block_data, dtype=np.float32)
            point_data = tmp_numpy.reshape(tmp_num, label_count + 3)

            # 处理节点连接数据块
            tmp_num = struct.unpack('<I', file.read(4))[0]

            # 读取连接关系 3个点，乘4位，乘单元数
            block_data = file.read(3 * 4 * tmp_num)
            tmp_numpy = np.frombuffer(block_data, dtype=np.int32)
            cell_data = tmp_numpy.reshape(tmp_num, 3)
            # 插入新列全为3个节点
            cell_type = np.full((1, tmp_num), 3)
            cell_data = np.insert(cell_data, 0, cell_type, axis=1)

            # 数据转换
            vertices = point_data[:, :3]
            cells = cell_data.ravel()
            mesh = pv.PolyData(vertices, cells)

            for idx in range(0, len(scalar_label)):
                mesh.point_data[scalar_label[idx]] = point_data[:, idx + 3]

            mesh.save(f'{vtk_file}/{partName}_{izone}.vtk', binary=True)

    print(f'{xpl_file}转换为VTK格式正常结束！')



if __name__ == '__main__':
    from pathlib import Path
    xpl_filename = Path(r'C:\Users\lenovo\PyCharmMiscProject\pythonProject\UI_SHOW\E_coat_ui\vtkModel\macro.xpl')
    vtk_filename = xpl_filename.parent
    read_XPL_type(xpl_filename, vtk_filename)
