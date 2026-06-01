"""12s规则判读 - 单次测量超过均值±2SD触发失控"""
from typing import List

from ..data.models import QCBatch, QCResult, WestgardRuleResult, AlertLevel
from .definitions import WestgardRuleType, WESTGARD_RULES_META


def check_12s(batch: QCBatch) -> WestgardRuleResult:
    """12s规则判读

    规则：单次测量超过均值±2SD触发失控（警告级）
    即任意单点满足 value > mean + 2*sd 或 value < mean - 2*sd

    Args:
        batch: 质控批次

    Returns:
        WestgardRuleResult: 规则判读结果
    """
    meta = WESTGARD_RULES_META[WestgardRuleType.RULE_12S]

    # 获取批次统计参数
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)

    if sd == 0:
        # SD为0时无法判断，保守返回未失控
        return WestgardRuleResult(
            rule_name="12s",
            triggered=False,
            alert_level=AlertLevel.INFO,
            description=meta.description,
            triggered_points=[],
            reason="SD为0，无法判断",
        )

    # 计算控制线
    upper_2sd = mean + 2 * sd
    lower_2sd = mean - 2 * sd

    # 检查触发点
    triggered_points = []
    for i, result in enumerate(batch.results):
        if result.value > upper_2sd or result.value < lower_2sd:
            triggered_points.append({
                "index": i,
                "value": result.value,
                "collect_time": result.collect_time.isoformat(),
                "deviation": (result.value - mean) / sd,
            })

    triggered = len(triggered_points) > 0

    # 构建原因描述
    if triggered:
        points_desc = "; ".join(
            f"第{p['index']+1}点={p['value']:.4f}({p['deviation']:+.2f}SD)"
            for p in triggered_points[:3]  # 最多显示3个点
        )
        reason = f"检测到{len(triggered_points)}个点超出±2SD范围({points_desc})"
    else:
        reason = "所有点在±2SD范围内"

    return WestgardRuleResult(
        rule_name="12s",
        triggered=triggered,
        alert_level=AlertLevel.WARNING if triggered else AlertLevel.INFO,
        description=meta.description,
        triggered_points=triggered_points,
        reason=reason,
    )


def _calculate_mean(batch: QCBatch) -> float:
    """计算批次均值"""
    values = batch.get_values()
    return sum(values) / len(values) if values else 0.0


def _calculate_sd(batch: QCBatch, mean: float) -> float:
    """计算批次标准差（样本标准差）"""
    values = batch.get_values()
    if len(values) < 2:
        return 0.0
    variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    return variance ** 0.5