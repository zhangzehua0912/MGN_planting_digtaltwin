import numpy as np
from scipy.spatial import cKDTree
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.preprocessing import PolynomialFeatures


def _normalize_new_x(new_x, n_features: int) -> np.ndarray:
    """
    将 new_x 规范为 (m, n_features) 的预测输入矩阵。

    @param new_x: 单/多因子预测点
    @param n_features: 训练因子个数
    """
    nx = np.asarray(new_x, dtype=float)
    if n_features == 1:
        if nx.ndim == 2 and nx.shape[0] == 1:
            nx = nx.ravel()
        return nx.reshape(-1, 1)
    if nx.ndim == 1:
        nx = nx.reshape(1, -1)
    if nx.shape[1] != n_features:
        raise ValueError(
            f"new_x 的列数应为 {n_features}（与特征数一致），但收到 {nx.shape[1]} 列。"
        )
    return nx


def polynormal_fitting_batch(*x, Y, new_x, n_fit=3, alpha=0.0):
    """
    对全部顶点/目标一次性多项式回归（向量化，避免逐点重复 fit）。

    @param x: 因子列表，每个长度 n_samples（如时间、电压）
    @param Y: (n_targets, n_samples) 或 (n_samples, n_targets)，每列/行对应一个实验点厚度
    @param new_x: 待预测自变量，同 polynormal_fitting
    @param n_fit: 多项式阶数
    @param alpha: Ridge 正则强度，0 为普通最小二乘
    @returns: (n_new, n_targets) 预测矩阵
    """
    X = np.column_stack(x)
    Y = np.asarray(Y, dtype=np.float64)
    if Y.ndim == 1:
        Y = Y.reshape(1, -1)
    if Y.shape[0] == X.shape[0]:
        pass
    elif Y.shape[1] == X.shape[0]:
        Y = Y.T
    else:
        raise ValueError(
            f"Y 形状 {Y.shape} 与样本数 {X.shape[0]} 不匹配，"
            "期望 (n_vertices, n_samples) 或 (n_samples, n_vertices)。"
        )

    poly = PolynomialFeatures(degree=n_fit, include_bias=False)
    X_poly = poly.fit_transform(X)
    if alpha > 0:
        model = Ridge(alpha=alpha).fit(X_poly, Y)
    else:
        model = LinearRegression().fit(X_poly, Y)

    nx = _normalize_new_x(new_x, len(x))
    return model.predict(poly.transform(nx))


def spatial_smooth_predictions(xyz: np.ndarray, values: np.ndarray, k: int = 8) -> np.ndarray:
    """
    基于 (X,Y,Z) 邻域均值的空间平滑，抑制逐点拟合带来的高频噪声。

    @param xyz: (n, 3) 坐标
    @param values: (n,) 预测厚度
    @param k: 邻域点数（含自身）
    """
    if k <= 1 or values.size == 0:
        return values
    k = min(k, values.size)
    tree = cKDTree(xyz)
    _, idx = tree.query(xyz, k=k)
    if k == 1:
        return values.copy()
    return np.mean(values[idx], axis=1)


def polynormal_fitting(*x, y, new_x, n_fit=3, return_equation=False, alpha=0.0):
    """
    单目标多项式拟合；内部调用批量接口。

    @param x: 一个或多个一维因子
    @param y: 一维目标（长度与样本数一致）
    @param new_x: 待预测点
    @param n_fit: 多项式阶数
    @param return_equation: 是否返回方程字符串
    @param alpha: Ridge 正则强度
    """
    y_arr = np.asarray(y, dtype=np.float64).reshape(1, -1)
    preds = polynormal_fitting_batch(*x, Y=y_arr, new_x=new_x, n_fit=n_fit, alpha=alpha)
    preds_list = preds[:, 0].tolist()

    if not return_equation:
        return preds_list

    X = np.column_stack(x)
    poly = PolynomialFeatures(degree=n_fit, include_bias=False)
    X_poly = poly.fit_transform(X)
    if alpha > 0:
        model = Ridge(alpha=alpha).fit(X_poly, y_arr.T)
    else:
        model = LinearRegression().fit(X_poly, y_arr.T)

    feature_names = [f"x{i + 1}" for i in range(len(x))]
    poly_names = poly.get_feature_names_out(feature_names)
    eq = [f"y = {model.intercept_[0]:.6g}"]
    for name, coef in zip(poly_names, model.coef_[0]):
        sign = " + " if coef >= 0 else " - "
        eq.append(f"{sign}{abs(coef):.6g}*{name}")
    return preds_list, "".join(eq)


if __name__ == '__main__':
    x1 = [2, 2.5, 4, 4.5, 7]
    y1 = [24, 26, 27, 30, 35]
    x2 = [1, 2, 3, 4, 5]
    x3 = [3, 6, 2, 5, 7]
    xv = [x1, x2, x3]
    pre = polynormal_fitting(*xv, y=y1, new_x=[[1, 2, 3], [1, 2, 4]], n_fit=1)
    print(pre)
