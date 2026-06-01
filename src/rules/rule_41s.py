"""41s规则判读 - 连续4次测量超过均值+1SD或连续4次低于均值-1SD触发失控"""
from typing import List

from ..data.models import QCBatch, QCResult, WestgardRuleResult, AlertLevel
from .definitions import WestgardRuleType, WESTGARD_RULES_META


def check_41s(batch: QCBatch) -> WestgardRuleResult:
    """41s规则判读

    规则：连续4次测量超过均值+1SD 或 连续4次低于均值-1SD触发失控（警告级）
    即任意连续4个点，都满足 value > mean + 1*sd 或 value < mean - 1*sd

    Args:
        batch: 质控批次

    Returns:
        WestgardRuleResult: 规则判读结果
    """
    meta = WESTGARD_RULES_META[WestgardRuleType.RULE_41S]

    # 获取批次统计参数
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)

    if sd == 0:
        # SD为0时无法判断，保守返回未失控
        return WestgardRuleResult(
            rule_name="4s",
            triggered=False,
            alert_level=AlertLevel.INFO,
            description=meta.description,
            triggered_points=[],
            reason="SD为0，无法判断",
        )

    # 计算控制线
    upper_1sd = mean + 1 * sd
    lower_1sd = mean - 1 * sd

    # 检查触发点：找出所有超过±1SD的点及其方向
    all_triggered_indices = []
    direction = []  # +1 表示高于+1SD，-1 表示低于-1SD

    for i, result in enumerate(batch.results):
        if result.value > upper_1sd:
            all_triggered_indices.append(i)
            direction.append(1)
        elif result.value < lower_1sd:
            all_triggered_indices.append(i)
            direction.append(-1)

    # 检查是否存在连续4个点都超过±1SD且方向相同（同侧）
    triggered_points = []
    i = 0
    while i <= len(all_triggered_indices) - 4:
        indices = [
            all_triggered_indices[i],
            all_triggered_indices[i + 1],
            all_triggered_indices[i + 2],
            all_triggered_indices[i + 3],
        ]

        # 检查索引是否连续
        if indices[1] != indices[0] + 1 or indices[2] != indices[1] + 1 or indices[3] != indices[2] + 1:
            i += 1
            continue

        # 检查方向是否相同（都在同一侧）
        directions = [direction[i], direction[i + 1], direction[i + 2], direction[i + 3]]
        all_same = all(d == directions[0] for d in directions)

        if all_same:
            # 找到连续4个方向相同的触发点
            for idx in indices:
                result = batch.results[idx]
                triggered_points.append({
                    "index": idx,
                    "value": result.value,
                    "collect_time": result.collect_time.isoformat(),
                    "deviation": (result.value - mean) / sd,
                })
            break
        i += 1

    triggered = len(triggered_points) >= 4

    # 构建原因描述
    if triggered:
        direction_desc = "高于" if direction[i] == 1 else "低于"
        points_desc = "; ".join(
            f"第{p['index']+1}点={p['value']:.4f}({p['deviation']:+.2f}SD)"
            for p in triggered_points[:4]
        )
        reason = f"检测到连续4个点{direction_desc}均值±1SD范围({points_desc})"
    else:
        reason = "未检测到连续4个点超出均值±1SD范围"

    return WestgardRuleResult(
        rule_name="4s",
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