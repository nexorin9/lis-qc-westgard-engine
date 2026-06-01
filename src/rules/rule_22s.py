"""22s规则判读 - 连续2次超过均值+2SD 且另外2次超过均值-2SD触发失控"""
from typing import List

from ..data.models import QCBatch, QCResult, WestgardRuleResult, AlertLevel
from .definitions import WestgardRuleType, WESTGARD_RULES_META


def check_22s(batch: QCBatch) -> WestgardRuleResult:
    """22s规则判读

    规则：连续2次超过均值+2SD 且另外2次超过均值-2SD触发失控（失控级）
    即同时满足：
    - 连续2个点 > mean + 2*sd
    - 连续另外2个点 < mean - 2*sd

    这4个点可以是高-高-低-低或低-低-高-高模式

    Args:
        batch: 质控批次

    Returns:
        WestgardRuleResult: 规则判读结果
    """
    meta = WESTGARD_RULES_META[WestgardRuleType.RULE_22S]

    # 获取批次统计参数
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)

    if sd == 0:
        # SD为0时无法判断，保守返回未失控
        return WestgardRuleResult(
            rule_name="22s",
            triggered=False,
            alert_level=AlertLevel.INFO,
            description=meta.description,
            triggered_points=[],
            reason="SD为0，无法判断",
        )

    # 计算控制线
    upper_2sd = mean + 2 * sd
    lower_2sd = mean - 2 * sd

    # 找出所有超过±2SD的点及其方向
    above_points = []  # 高于+2SD的点
    below_points = []   # 低于-2SD的点

    for i, result in enumerate(batch.results):
        if result.value > upper_2sd:
            above_points.append({
                "index": i,
                "value": result.value,
                "collect_time": result.collect_time.isoformat(),
                "deviation": (result.value - mean) / sd,
            })
        elif result.value < lower_2sd:
            below_points.append({
                "index": i,
                "value": result.value,
                "collect_time": result.collect_time.isoformat(),
                "deviation": (result.value - mean) / sd,
            })

    # 检查是否有连续2个高于+2SD且连续2个低于-2SD
    triggered_points = []

    # 模式1：高-高-低-低 (先连续2个高，再连续2个低)
    if len(above_points) >= 2 and len(below_points) >= 2:
        # 检查above_points中是否有连续2个
        for i in range(len(above_points) - 1):
            idx0 = above_points[i]["index"]
            idx1 = above_points[i + 1]["index"]
            if idx1 == idx0 + 1:  # 连续
                # 找到了连续2个高于+2SD的点
                # 现在检查是否有连续2个低于-2SD的点，且在above之后
                for j in range(len(below_points) - 1):
                    idx2 = below_points[j]["index"]
                    idx3 = below_points[j + 1]["index"]
                    if idx3 == idx2 + 1:  # 连续
                        # 检查顺序：低-低应该在高-高之后
                        if idx2 > idx1:  # 低-低在高-高之后
                            triggered_points = [above_points[i], above_points[i + 1],
                                              below_points[j], below_points[j + 1]]
                            break

        # 模式2：低-低-高-高 (先连续2个低，再连续2个高)
        if not triggered_points:
            for i in range(len(below_points) - 1):
                idx0 = below_points[i]["index"]
                idx1 = below_points[i + 1]["index"]
                if idx1 == idx0 + 1:  # 连续
                    # 找到了连续2个低于-2SD的点
                    # 现在检查是否有连续2个高于+2SD的点，且在高之后
                    for j in range(len(above_points) - 1):
                        idx2 = above_points[j]["index"]
                        idx3 = above_points[j + 1]["index"]
                        if idx3 == idx2 + 1:  # 连续
                            # 检查顺序：高-高应该在低-低之后
                            if idx2 > idx1:  # 高-高在低-低之后
                                triggered_points = [below_points[i], below_points[i + 1],
                                                  above_points[j], above_points[j + 1]]
                                break

    triggered = len(triggered_points) >= 4

    # 构建原因描述
    if triggered:
        points_desc = "; ".join(
            f"第{p['index']+1}点={p['value']:.4f}({p['deviation']:+.2f}SD)"
            for p in triggered_points[:4]
        )
        reason = f"检测到2高2低模式：{points_desc}"
    else:
        reason = "未检测到连续2高2低模式"

    return WestgardRuleResult(
        rule_name="22s",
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