"""Westgard规则引擎聚合器单元测试"""
import pytest
from datetime import datetime
from src.data.models import QCBatch, QCResult, QCLevel
from src.rules.engine import (
    evaluate_batch,
    evaluate_batch_with_rules,
    EngineConfig,
    OutOfControlLevel,
)
from src.rules.definitions import WestgardRuleType


def make_result(value: float, day: int) -> QCResult:
    """创建测试用QCResult"""
    return QCResult(
        instrument_id="TEST001",
        test_code="GLU",
        level=QCLevel.MEDIUM,
        value=value,
        unit="mg/dL",
        collect_time=datetime(2026, 1, day),
    )


class TestEngine:
    """规则引擎测试"""

    def test_normal_batch_under_control(self):
        """测试：正常批次全部在控"""
        results = [make_result(100.0, i) for i in range(1, 21)]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = evaluate_batch(batch)
        assert result.overall_status == OutOfControlLevel.OK
        assert result.warning_count == 0
        assert result.critical_count == 0
        assert result.is_under_control is True

    def test_trigger_12s_warning(self):
        """测试：触发12s规则警告"""
        results = [make_result(102.5, 1)] + [make_result(100.0, i) for i in range(2, 21)]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = evaluate_batch(batch)
        assert result.warning_count > 0
        triggered_names = [r.rule_name for r in result.triggered_rules]
        assert "12s" in triggered_names

    def test_trigger_13s_critical(self):
        """测试：触发13s规则失控"""
        results = (
            [make_result(103.5, 1), make_result(103.5, 2), make_result(103.5, 3)] +
            [make_result(100.0, i) for i in range(4, 21)]
        )
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = evaluate_batch(batch)
        assert result.critical_count > 0
        triggered_names = [r.rule_name for r in result.triggered_rules]
        assert "13s" in triggered_names

    def test_multi_rule_trigger(self):
        """测试：多个规则同时触发"""
        # 98.0->105.0触发R4s(diff=7>4SD)，105.0连续3个触发13s，105.0也触发12s
        results = (
            [make_result(98.0, 1), make_result(105.0, 2), make_result(105.0, 3), make_result(105.0, 4)] +
            [make_result(100.0, i) for i in range(5, 21)]
        )
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = evaluate_batch(batch)
        assert len(result.triggered_rules) >= 2

    def test_specific_rules_only(self):
        """测试：只运行指定规则"""
        results = (
            [make_result(103.5, 1), make_result(103.5, 2), make_result(103.5, 3)] +
            [make_result(100.0, i) for i in range(4, 21)]
        )
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = evaluate_batch_with_rules(batch, [
            WestgardRuleType.RULE_12S,
            WestgardRuleType.RULE_22S,
        ])
        triggered_names = [r.rule_name for r in result.triggered_rules]
        assert "13s" not in triggered_names

    def test_config_exclude_rules(self):
        """测试：配置排除特定规则"""
        results = [make_result(102.5, 1)] + [make_result(100.0, i) for i in range(2, 21)]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        config = EngineConfig(
            enabled_rules=[WestgardRuleType.RULE_13S]
        )
        result = evaluate_batch(batch, config)
        triggered_names = [r.rule_name for r in result.triggered_rules]
        assert "12s" not in triggered_names

    def test_rule_summary_property(self):
        """测试：规则汇总属性"""
        results = [make_result(102.5, 1)] + [make_result(100.0, i) for i in range(2, 21)]
        batch = QCBatch(
            batch_id='TEST_BATCH',
            instrument_id="TEST001",
            test_code="GLU",
            level=QCLevel.MEDIUM,
            results=results,
            mean=100.0,
            sd=1.0,
        )
        result = evaluate_batch(batch)
        summary = result.rule_summary
        assert isinstance(summary, dict)
        assert "12s" in summary


if __name__ == "__main__":
    pytest.main([__file__, "-v"])