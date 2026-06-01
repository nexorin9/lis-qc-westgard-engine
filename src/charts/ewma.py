"""EWMA（指数加权移动平均）控制图计算模块

EWMA控制图用于检测过程中的微小漂移，对均值的变化比Levey-Jennings图更敏感。
Lambda值越小，对历史数据权重越高，对小漂移检测越敏感。
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class EWMAResult:
    """EWMA计算结果"""
    ewma_values: list  # 每个点的EWMA值
    center_line: float  # 中心线（均值）
    ucl: float  # 上控制限
    lcl: float  # 下控制限
    sigma: float  # 标准差
    lambda_: float  # 权重因子
    l_value: float  # 控制限系数（默认3）
    observations: list  # 原始观测值
    out_of_control_indices: list = field(default_factory=list)  # 失控点索引


class EWMAChart:
    """EWMA控制图计算器

    使用指数加权移动平均检测过程中的微小漂移。
    适用于连续变量的小漂移检测，比传统控制图更敏感。

    Attributes:
        lambda_: 权重因子 (0 < lambda <= 1)，通常取 0.1-0.3
        l_value: 控制限系数，默认3（3-sigma）
    """

    DEFAULT_LAMBDA = 0.2  # 默认权重因子
    DEFAULT_L = 3.0  # 默认控制限系数

    def __init__(self, lambda_: float = DEFAULT_LAMBDA, l_value: float = DEFAULT_L):
        """初始化EWMA计算器

        Args:
            lambda_: 权重因子，建议范围 0.1-0.3
            l_value: 控制限系数，默认3
        """
        if not 0 < lambda_ <= 1:
            raise ValueError(f"lambda_ must be in (0, 1], got {lambda_}")
        if l_value <= 0:
            raise ValueError(f"l_value must be positive, got {l_value}")

        self.lambda_ = lambda_
        self.l_value = l_value

    def calculate(
        self,
        observations: list,
        center_line: float,
        sigma: float
    ) -> EWMAResult:
        """计算EWMA控制图

        Args:
            observations: 观测值列表
            center_line: 中心线（均值）
            sigma: 标准差

        Returns:
            EWMAResult: 包含EWMA值、控制限和失控点信息
        """
        if not observations:
            raise ValueError("observations cannot be empty")
        if sigma <= 0:
            raise ValueError(f"sigma must be positive, got {sigma}")

        n = len(observations)
        ewma_values = []
        out_of_control_indices = []

        # 控制限计算因子: L * sigma * sqrt(lambda / (2 - lambda))
        control_factor = self.l_value * sigma * self._sqrt_lambda_factor()

        # 第一个EWMA值等于中心线
        ewma = center_line
        ewma_values.append(ewma)

        # 迭代计算EWMA值
        for i, obs in enumerate(observations[1:], start=1):
            ewma = self.lambda_ * obs + (1 - self.lambda_) * ewma
            ewma_values.append(ewma)

            # 检查是否超出控制限
            if ewma > center_line + control_factor or ewma < center_line - control_factor:
                out_of_control_indices.append(i)

        # 控制限在整个序列上保持一致（基于初始sigma）
        ucl = center_line + control_factor
        lcl = center_line - control_factor

        return EWMAResult(
            ewma_values=ewma_values,
            center_line=center_line,
            ucl=ucl,
            lcl=lcl,
            sigma=sigma,
            lambda_=self.lambda_,
            l_value=self.l_value,
            observations=observations,
            out_of_control_indices=out_of_control_indices,
        )

    def _sqrt_lambda_factor(self) -> float:
        """计算EWMA控制限因子中的lambda相关部分

        sqrt(lambda / (2 - lambda))
        """
        return (self.lambda_ / (2 - self.lambda_)) ** 0.5

    def is_out_of_control(self, result: EWMAResult, index: int) -> bool:
        """检查指定索引的EWMA值是否失控

        Args:
            result: EWMA计算结果
            index: 观测值索引

        Returns:
            bool: True if out of control
        """
        if index < 0 or index >= len(result.ewma_values):
            raise IndexError(f"index {index} out of range")

        ewma = result.ewma_values[index]
        return ewma > result.ucl or ewma < result.lcl

    def get_shift_detection_sensitivity(self) -> str:
        """返回当前lambda设置下的漂移检测灵敏度描述

        Returns:
            str: 灵敏度描述
        """
        if self.lambda_ <= 0.1:
            return "高灵敏度（对小漂移非常敏感，需较长历史数据）"
        elif self.lambda_ <= 0.2:
            return "中等灵敏度（平衡方案，推荐日常使用）"
        elif self.lambda_ <= 0.3:
            return "较低灵敏度（对较大漂移敏感，响应较快）"
        else:
            return "低灵敏度（接近Shewhart控制图）"


def calculate_ewma_from_batch(
    values: list,
    mean: Optional[float] = None,
    sd: Optional[float] = None,
    lambda_: float = 0.2
) -> EWMAResult:
    """从批次数据快速计算EWMA控制图

    如果未提供mean和sd，从数据中自动计算。

    Args:
        values: 测量值列表
        mean: 均值（可选）
        sd: 标准差（可选）
        lambda_: 权重因子

    Returns:
        EWMAResult: EWMA计算结果
    """
    import statistics

    if mean is None:
        mean = statistics.mean(values)
    if sd is None:
        sd = statistics.stdev(values) if len(values) > 1 else 0.0

    chart = EWMAChart(lambda_=lambda_)
    return chart.calculate(values, mean, sd)
