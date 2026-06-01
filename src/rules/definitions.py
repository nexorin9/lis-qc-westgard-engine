"""Westgard规则元数据定义"""
from dataclasses import dataclass
from enum import Enum


class WestgardRuleType(Enum):
    """Westgard规则类型枚举"""
    RULE_12S = "12s"
    RULE_13S = "13s"
    RULE_22S = "22s"
    RULE_R4S = "R4s"
    RULE_41S = "41s"
    RULE_10X = "10x"


@dataclass
class WestgardRuleMeta:
    """Westgard规则元数据

    包含规则的名称、描述、告警级别和参数结构
    """
    rule_type: WestgardRuleType
    name: str
    description: str
    alert_level: str  # "INFO", "WARNING", "CRITICAL"
    short_code: str  # 用于显示的简短代码，如 "12s"

    @property
    def rule_code(self) -> str:
        """返回规则代码，如 '12s'"""
        return self.short_code


# Westgard规则元数据表
WESTGARD_RULES_META = {
    WestgardRuleType.RULE_12S: WestgardRuleMeta(
        rule_type=WestgardRuleType.RULE_12S,
        name="12s规则",
        description="单次测量超过均值±2SD触发失控（警告级）",
        alert_level="WARNING",
        short_code="12s",
    ),
    WestgardRuleType.RULE_13S: WestgardRuleMeta(
        rule_type=WestgardRuleType.RULE_13S,
        name="13s规则",
        description="连续3次测量超过均值±3SD触发失控（失控级）",
        alert_level="CRITICAL",
        short_code="13s",
    ),
    WestgardRuleType.RULE_22S: WestgardRuleMeta(
        rule_type=WestgardRuleType.RULE_22S,
        name="22s规则",
        description="连续2次超过均值+2SD 且另外2次超过均值-2SD触发失控（失控级）",
        alert_level="CRITICAL",
        short_code="22s",
    ),
    WestgardRuleType.RULE_R4S: WestgardRuleMeta(
        rule_type=WestgardRuleType.RULE_R4S,
        name="R4s规则",
        description="连续2次测量相差超过4SD触发失控（失控级）",
        alert_level="CRITICAL",
        short_code="R4s",
    ),
    WestgardRuleType.RULE_41S: WestgardRuleMeta(
        rule_type=WestgardRuleType.RULE_41S,
        name="41s规则",
        description="连续4次测量超过均值+1SD 或 连续4次低于均值-1SD触发失控（警告级）",
        alert_level="WARNING",
        short_code="41s",
    ),
    WestgardRuleType.RULE_10X: WestgardRuleMeta(
        rule_type=WestgardRuleType.RULE_10X,
        name="10x规则",
        description="连续10次测量落在均值同一侧触发失控（警告级）",
        alert_level="WARNING",
        short_code="10x",
    ),
}


def get_rule_meta(rule_type: WestgardRuleType) -> WestgardRuleMeta:
    """获取规则元数据"""
    return WESTGARD_RULES_META[rule_type]


def get_all_rule_types() -> list:
    """获取所有规则类型列表"""
    return list(WestgardRuleType)


def get_rule_description(rule_type: WestgardRuleType) -> str:
    """获取规则描述"""
    return WESTGARD_RULES_META[rule_type].description