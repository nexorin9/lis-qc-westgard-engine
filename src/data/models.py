"""质控数据相关数据类定义"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class QCLevel(Enum):
    """质控品级别"""
    LOW = "L"
    MEDIUM = "M"
    HIGH = "H"


class AlertLevel(Enum):
    """告警级别"""
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


@dataclass
class QCResult:
    """单次测量结果"""
    instrument_id: str
    test_code: str
    level: QCLevel
    value: float
    unit: str
    collect_time: datetime
    lot_number: str = ""
    expires_time: Optional[datetime] = None

    def __post_init__(self):
        if isinstance(self.level, str):
            self.level = QCLevel(self.level)


@dataclass
class QCBatch:
    """一批次测量（一组连续测量点）"""
    batch_id: str
    instrument_id: str
    test_code: str
    level: QCLevel
    results: list = field(default_factory=list)
    mean: Optional[float] = None
    sd: Optional[float] = None
    lot_number: str = ""

    def add_result(self, result: QCResult) -> None:
        """添加测量点到批次"""
        self.results.append(result)

    def get_values(self) -> list:
        """获取所有测量值"""
        return [r.value for r in self.results]

    def get_times(self) -> list:
        """获取所有测量时间"""
        return [r.collect_time for r in self.results]


@dataclass
class WestgardRuleResult:
    """Westgard规则判读结果"""
    rule_name: str
    triggered: bool
    alert_level: AlertLevel
    description: str
    triggered_points: list = field(default_factory=list)
    reason: str = ""

    def __post_init__(self):
        if isinstance(self.alert_level, str):
            self.alert_level = AlertLevel(self.alert_level)