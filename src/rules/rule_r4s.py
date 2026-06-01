"""R4s规则判读 - 连续2次测量相差超过4SD触发失控"""
from typing import List

from ..data.models import QCBatch, QCResult, WestgardRuleResult, AlertLevel
from .definitions import WestgardRuleType, WESTGARD_RULES_META


def check_r4s(batch: QCBatch) -> WestgardRuleResult:
    """R4s规则判读

    规则：连续2次测量相差超过4SD触发失控（失控级）
    即任意连续2个点，满足 |value[i] - value[i-1]| > 4 * SD

    Args:
        batch: 质控批次

    Returns:
        WestgardRuleResult: 规则判读结果
    """
    meta = WESTGARD_RULES_META[WestgardRuleType.RULE_R4S]

    # 获取批次统计参数
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)

    if sd == 0:
        # SD为0时无法判断，保守返回未失控
        return WestgardRuleResult(
            rule_name="R4s",
            triggered=False,
            alert_level=AlertLevel.INFO,
            description=meta.description,
            triggered_points=[],
            reason="SD为0，无法判断",
        )

    # 计算控制线
    max_diff = 4 * sd

    # 检查触发点：找出所有连续2个点相差超过4SD的位置
    triggered_points = []
    for i in range(1, len(batch.results)):
        prev_result = batch.results[i - 1]
        curr_result = batch.results[i]

        diff = abs(curr_result.value - prev_result.value)
        if diff > max_diff:
            # 计算相对偏差
            deviation = diff / sd
            triggered_points.append({
                "index": i,
                "value": curr_result.value,
                "prev_value": prev_result.value,
                "collect_time": curr_result.collect_time.isoformat(),
                "prev_collect_time": prev_result.collect_time.isoformat(),
                "diff": diff,
                "deviation": deviation,
            })

    triggered = len(triggered_points) > 0

    # 构建原因描述
    if triggered:
        points_desc = "; ".join(
            f"第{p['index']}点与第{p['index']-1}点差值={p['diff']:.4f}({p['deviation']:.2f}SD)"
            for p in triggered_points[:3]  # 最多显示3组
        )
        reason = f"检测到{len(triggered_points)}组连续测量相差超过4SD({points_desc})"
    else:
        reason = "所有连续测量差值均在4SD范围内"

    return WestgardRuleResult(
        rule_name="R4s",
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