"""13s规则判读 - 连续3次测量超过均值±3SD触发失控"""
from typing import List

from ..data.models import QCBatch, QCResult, WestgardRuleResult, AlertLevel
from .definitions import WestgardRuleType, WESTGARD_RULES_META


def check_13s(batch: QCBatch) -> WestgardRuleResult:
    """13s规则判读

    规则：连续3次测量超过均值±3SD触发失控（失控级）
    即任意连续3个点，都满足 value > mean + 3*sd 或 value < mean - 3*sd

    Args:
        batch: 质控批次

    Returns:
        WestgardRuleResult: 规则判读结果
    """
    meta = WESTGARD_RULES_META[WestgardRuleType.RULE_13S]

    # 获取批次统计参数
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)

    if sd == 0:
        # SD为0时无法判断，保守返回未失控
        return WestgardRuleResult(
            rule_name="13s",
            triggered=False,
            alert_level=AlertLevel.INFO,
            description=meta.description,
            triggered_points=[],
            reason="SD为0，无法判断",
        )

    # 计算控制线
    upper_3sd = mean + 3 * sd
    lower_3sd = mean - 3 * sd

    # 检查触发点：找出所有超过±3SD的点
    all_triggered_indices = []
    for i, result in enumerate(batch.results):
        if result.value > upper_3sd or result.value < lower_3sd:
            all_triggered_indices.append(i)

    # 检查是否存在连续3个点都超过±3SD且方向相同（同侧）
    triggered_points = []
    i = 0
    while i <= len(all_triggered_indices) - 3:
        idx0 = all_triggered_indices[i]
        idx1 = all_triggered_indices[i + 1]
        idx2 = all_triggered_indices[i + 2]

        # 检查索引是否连续
        if idx1 != idx0 + 1 or idx2 != idx1 + 1:
            i += 1
            continue

        # 检查方向是否相同（都在同一侧）
        val0 = batch.results[idx0].value
        val1 = batch.results[idx1].value
        val2 = batch.results[idx2].value

        all_above = val0 > upper_3sd and val1 > upper_3sd and val2 > upper_3sd
        all_below = val0 < lower_3sd and val1 < lower_3sd and val2 < lower_3sd

        if all_above or all_below:
            # 找到连续3个方向相同的触发点
            for idx in [idx0, idx1, idx2]:
                result = batch.results[idx]
                triggered_points.append({
                    "index": idx,
                    "value": result.value,
                    "collect_time": result.collect_time.isoformat(),
                    "deviation": (result.value - mean) / sd,
                })
            break
        i += 1

    triggered = len(triggered_points) >= 3

    # 构建原因描述
    if triggered:
        points_desc = "; ".join(
            f"第{p['index']+1}点={p['value']:.4f}({p['deviation']:+.2f}SD)"
            for p in triggered_points[:3]
        )
        reason = f"检测到连续3个点超出±3SD范围({points_desc})"
    else:
        reason = "未检测到连续3个点超出±3SD范围"

    return WestgardRuleResult(
        rule_name="13s",
        triggered=triggered,
        alert_level=AlertLevel.CRITICAL if triggered else AlertLevel.INFO,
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