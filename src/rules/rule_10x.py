"""10x规则判读 - 连续10次测量落在均值同一侧触发失控"""
from typing import List

from ..data.models import QCBatch, QCResult, WestgardRuleResult, AlertLevel
from .definitions import WestgardRuleType, WESTGARD_RULES_META


def check_10x(batch: QCBatch) -> WestgardRuleResult:
    """10x规则判读

    规则：连续10次测量落在均值同一侧触发失控（警告级）
    即连续10个点，都满足 value > mean 或 都满足 value < mean

    Args:
        batch: 质控批次

    Returns:
        WestgardRuleResult: 规则判读结果
    """
    meta = WESTGARD_RULES_META[WestgardRuleType.RULE_10X]

    # 获取批次统计参数
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)

    # 检查触发点：找出所有连续10个点都在均值同一侧的位置
    triggered_points = []

    for start in range(len(batch.results) - 9):
        end = start + 10
        window = batch.results[start:end]

        # 检查这10个点是否都在均值同一侧
        above_count = sum(1 for r in window if r.value > mean)
        below_count = sum(1 for r in window if r.value < mean)

        # 全部10个点都在一侧（不考虑恰好等于均值的情况）
        if above_count == 10 or below_count == 10:
            # 找到触发点
            side = "高于" if above_count == 10 else "低于"
            for i, result in enumerate(window):
                triggered_points.append({
                    "index": start + i,
                    "value": result.value,
                    "collect_time": result.collect_time.isoformat(),
                    "deviation": (result.value - mean) / sd if sd > 0 else 0.0,
                })
            break

    triggered = len(triggered_points) >= 10

    # 构建原因描述
    if triggered:
        direction_desc = "高于" if batch.results[triggered_points[0]["index"]].value > mean else "低于"
        points_desc = "; ".join(
            f"第{p['index']+1}点={p['value']:.4f}({p['deviation']:+.2f}SD)"
            for p in triggered_points[:5]
        )
        if len(triggered_points) > 5:
            points_desc += f"...(共{len(triggered_points)}点)"
        reason = f"检测到连续10个点{direction_desc}均值({points_desc})"
    else:
        reason = "未检测到连续10个点落在均值同一侧"

    return WestgardRuleResult(
        rule_name="10x",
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