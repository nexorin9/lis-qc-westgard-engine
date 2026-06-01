"""Westgard规则引擎聚合器"""
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from enum import Enum

from ..data.models import QCBatch, WestgardRuleResult, AlertLevel
from .definitions import WestgardRuleType, WESTGARD_RULES_META
from .rule_12s import check_12s
from .rule_13s import check_13s
from .rule_22s import check_22s
from .rule_r4s import check_r4s
from .rule_41s import check_41s
from .rule_10x import check_10x


class OutOfControlLevel(Enum):
    """失控级别枚举"""
    OK = "OK"           # 在控
    WARNING = "WARNING"  # 警告
    CRITICAL = "CRITICAL"  # 失控


# 规则与判读函数映射
RULE_CHECKERS = {
    WestgardRuleType.RULE_12S: check_12s,
    WestgardRuleType.RULE_13S: check_13s,
    WestgardRuleType.RULE_22S: check_22s,
    WestgardRuleType.RULE_R4S: check_r4s,
    WestgardRuleType.RULE_41S: check_41s,
    WestgardRuleType.RULE_10X: check_10x,
}


@dataclass
class EngineResult:
    """规则引擎综合判读结果"""
    batch_id: str
    test_code: str
    overall_status: OutOfControlLevel
    triggered_rules: List[WestgardRuleResult]
    warning_count: int
    critical_count: int
    total_points: int
    mean: Optional[float] = None
    sd: Optional[float] = None

    @property
    def is_under_control(self) -> bool:
        """是否在控"""
        return self.overall_status == OutOfControlLevel.OK

    @property
    def rule_summary(self) -> Dict[str, bool]:
        """规则触发汇总"""
        return {r.rule_name: r.triggered for r in self.triggered_rules}


@dataclass
class EngineConfig:
    """规则引擎配置"""
    enabled_rules: List[WestgardRuleType] = None
    critical_as_warning: bool = False  # 是否将CRITICAL降级为WARNING

    def __post_init__(self):
        if self.enabled_rules is None:
            self.enabled_rules = list(WestgardRuleType)


def evaluate_batch(batch: QCBatch, config: Optional[EngineConfig] = None) -> EngineResult:
    """对批次运行所有启用的Westgard规则，返回综合判读结果

    Args:
        batch: 质控批次
        config: 引擎配置（可选）

    Returns:
        EngineResult: 综合判读结果
    """
    if config is None:
        config = EngineConfig()

    # 获取批次统计参数
    mean = batch.mean if batch.mean is not None else _calculate_mean(batch)
    sd = batch.sd if batch.sd is not None else _calculate_sd(batch, mean)

    # 运行所有启用的规则
    triggered_rules: List[WestgardRuleResult] = []
    warning_count = 0
    critical_count = 0

    for rule_type in config.enabled_rules:
        checker = RULE_CHECKERS.get(rule_type)
        if checker is None:
            continue

        result = checker(batch)

        if result.triggered:
            # 判断是否降级
            alert_level = result.alert_level
            if config.critical_as_warning and alert_level == AlertLevel.CRITICAL:
                alert_level = AlertLevel.WARNING

            triggered_rules.append(result)

            if alert_level == AlertLevel.WARNING:
                warning_count += 1
            elif alert_level == AlertLevel.CRITICAL:
                critical_count += 1

    # 综合判定失控级别
    if critical_count > 0:
        overall_status = OutOfControlLevel.CRITICAL
    elif warning_count > 0:
        overall_status = OutOfControlLevel.WARNING
    else:
        overall_status = OutOfControlLevel.OK

    return EngineResult(
        batch_id=batch.batch_id if hasattr(batch, 'batch_id') else "",
        test_code=batch.test_code,
        overall_status=overall_status,
        triggered_rules=triggered_rules,
        warning_count=warning_count,
        critical_count=critical_count,
        total_points=len(batch.results),
        mean=mean,
        sd=sd,
    )


def evaluate_batch_with_rules(
    batch: QCBatch,
    rule_types: List[WestgardRuleType]
) -> EngineResult:
    """对批次运行指定规则的便捷方法

    Args:
        batch: 质控批次
        rule_types: 要运行的规则类型列表

    Returns:
        EngineResult: 综合判读结果
    """
    config = EngineConfig(enabled_rules=rule_types)
    return evaluate_batch(batch, config)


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