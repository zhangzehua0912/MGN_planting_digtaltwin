import numpy as np

from function.multiFactor import polynormal_fitting_batch, spatial_smooth_predictions


def fit_result(
    result,
    x_values,
    new_x,
    n_fit=1,
    label='pre_result',
    smooth_k=8,
    ridge_alpha=1e-6,
):
    """
    对 section 内全部顶点批量拟合工艺参数-厚度关系并预测。

    @param result: section -> DataFrame（含 X,Y,Z 与各工况厚度列）
    @param x_values: 因子列表，如 [[时间...], [电压...]]
    @param new_x: 待预测工艺点，如 [[203, 320]]
    @param n_fit: 多项式阶数，工况点少时建议 1~2
    @param label: 预测列名
    @param smooth_k: >1 时对预测厚度做 XYZ 邻域平滑；0/1 表示不平滑
    @param ridge_alpha: Ridge 正则，减轻异常工况点带来的剧烈波动
    @returns: (fitted_results, new_x)
    """
    fitted_results = {}
    for section, df in result.items():
        df = df.copy()
        thickness_cols = df.columns[3:]
        Y = df[thickness_cols].to_numpy(dtype=np.float64)

        preds = polynormal_fitting_batch(
            *x_values,
            Y=Y,
            new_x=new_x,
            n_fit=n_fit,
            alpha=ridge_alpha,
        )

        if smooth_k > 1:
            xyz = df[['X', 'Y', 'Z']].to_numpy(dtype=np.float64)
            for j in range(preds.shape[0]):
                preds[j] = spatial_smooth_predictions(xyz, preds[j], k=smooth_k)

        df[label] = preds.T.tolist()
        fitted_results[section] = df

    return fitted_results, new_x
